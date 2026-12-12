"""
Electrical Transmission Zone Grid Asset Stress & Maintenance Dispatch Assistant
MVP – training & export pipeline
================================
Ports the FINAL design from "ML Capstone.ipynb" (sliding-threshold v3):

  1. Load IESO zonal demand (2022 → current year) and clean it
     (dedupe, re-index hourly, interpolate ≤6 h gaps, Hampel spike removal)
  2. Feature engineering (calendar/cyclic, 24h/168h rolling stats, ramps, PAR)
  3. Statistical layer with SLIDING thresholds (reference = previous year)
     → severity tier Normal / Watch / Warning / Critical, stress = Warning|Critical
  4. Direct multi-horizon ML: XGBoost + CatBoost per zone × horizon (T+1…T+24),
     ensemble = average, decision threshold tuned on the validation year
  5. v3 priority matrix (Severity × Persistence, cut-offs = 30/70/92nd pct of validation year, per issue hour)
  6. Exports everything the Streamlit app needs into one artifacts folder.

Run:  python mvp_pipeline.py --out artifacts            (full: 24 horizons)
      python mvp_pipeline.py --out artifacts --fast     (quicker: fewer trees)
"""
from __future__ import annotations

import argparse
import json
import os
import time

import numpy as np
import pandas as pd
from sklearn.metrics import (average_precision_score, f1_score, precision_recall_curve,
                             precision_score, recall_score, roc_auc_score)

# ───────────────────────────── configuration ─────────────────────────────
ZONAL_URL = "https://reports-public.ieso.ca/public/DemandZonal/PUB_DemandZonal_{}.csv"
ZONES = ["Northwest", "Northeast", "Ottawa", "East", "Toronto",
         "Essa", "Bruce", "Southwest", "Niagara", "West"]
FIRST_YEAR = 2022

TRAIN_END, VAL_END = "2024-12-31 23:00", "2025-12-31 23:00"   # train ≤2024, validate 2025, test 2026+
HORIZONS = list(range(1, 25))
ISSUE_HOUR = 6                                                 # default daily outlook issued 06:00
ISSUE_HOURS = list(range(24))                                  # priorities computed for every hour (hourly scoring)
BOARD_HOURS = [0, 6, 12, 18]                                   # published priority board (final operating setup)
PRIORITY_QS = [0.30, 0.70, 0.92]                               # priority cut-off quantiles chosen by FX2 (ADR 0001)

Z_WARN, Z_CRIT = 2.0, 3.0
IQR_MILD, IQR_EXT = 1.5, 3.0
CAP_PCTL, MIN_CAP_FRAC = 0.99, 0.05

FEATURES = ["demand", "hour", "dayofweek", "month", "is_weekend", "season",
            "hour_sin", "hour_cos", "dow_sin", "dow_cos", "month_sin", "month_cos",
            "roll_mean_24h", "roll_std_24h", "roll_mean_168h", "roll_std_168h",
            "ramp_1h", "abs_ramp_1h", "PAR_prev_day"]
STAT_FEATURES = ["z_profile", "z_rolling", "severity_score", "dev_MW",
                 "above_P95", "iqr_ext", "stress"]

SEV_LABELS = ["Low", "Moderate", "High", "Extreme"]
PER_LABELS = ["Brief", "Short", "Sustained", "Prolonged"]
PRIORITY = {                       # rows = severity, columns = persistence
    "Extreme":  ["P3", "P2", "P1", "P1"],
    "High":     ["P3", "P2", "P2", "P1"],
    "Moderate": ["P4", "P3", "P3", "P2"],
    "Low":      ["P4", "P4", "P3", "P3"],
}
PRIORITY_NAME = {"P1": "Act now", "P2": "Prepare", "P3": "Monitor", "P4": "Routine"}
SEASON_MAP = {12: 1, 1: 1, 2: 1, 3: 2, 4: 2, 5: 2, 6: 3, 7: 3, 8: 3, 9: 4, 10: 4, 11: 4}


# ───────────────────────────── 1. data ─────────────────────────────
DOWNLOAD_ATTEMPTS = 3      # tries per yearly file before giving up
RETRY_WAIT_S = 2           # seconds before the 2nd try, doubled before the 3rd


def _not_published(e: Exception) -> bool:
    """True only when IESO answers 404, i.e. that year's file does not exist yet."""
    return getattr(e, "code", None) == 404


def load_raw(first_year: int = FIRST_YEAR, last_year: int | None = None) -> pd.DataFrame:
    """Download every available IESO zonal-demand year and stack them.

    A year whose file does not exist yet (HTTP 404, e.g. on 1 January) is skipped. Any other
    failure (dropped connection, timeout, server error) is retried, then raised: skipping it
    would quietly build the board from older data (defect D8)."""
    last_year = last_year or pd.Timestamp.now().year
    frames = []
    for y in range(first_year, last_year + 1):
        for attempt in range(1, DOWNLOAD_ATTEMPTS + 1):
            try:
                frames.append(pd.read_csv(ZONAL_URL.format(y), skiprows=3))
                print(f"  loaded {y}")
                break
            except Exception as e:
                if _not_published(e):
                    print(f"  skipped {y}: not published yet ({e})")
                    break
                if attempt == DOWNLOAD_ATTEMPTS:
                    raise RuntimeError(f"IESO {y} file failed after {attempt} tries: {e}") from e
                print(f"  retrying {y} ({attempt}/{DOWNLOAD_ATTEMPTS}): {e}")
                time.sleep(RETRY_WAIT_S * 2 ** (attempt - 1))
    if not frames:
        raise RuntimeError(f"No IESO zonal-demand file found for {first_year}–{last_year}")
    return pd.concat(frames, ignore_index=True)


def hampel_clean(s, window=24, n_sigma=5, max_len=6):
    """Remove short spikes far from the centred rolling median."""
    med = s.rolling(window, center=True, min_periods=1).median()
    mad = (s - med).abs().rolling(window, center=True, min_periods=1).median()
    floor = 0.10 * s.median()
    flags = (s - med).abs() > np.maximum(n_sigma * 1.4826 * mad, floor)
    run_id = (flags != flags.shift()).cumsum()
    flags = flags & (flags.groupby(run_id).transform("size") <= max_len)
    return s.mask(flags).interpolate(method="time"), int(flags.sum())


def clean(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    raw = raw.copy()
    raw["Datetime"] = pd.to_datetime(raw["Date"]) + pd.to_timedelta(raw["Hour"] - 1, unit="h")
    dz = raw.drop_duplicates().drop_duplicates(subset="Datetime", keep="first")
    dz = dz.set_index("Datetime").sort_index()[ZONES]
    dz[dz <= 0] = np.nan
    full = pd.date_range(dz.index.min(), dz.index.max(), freq="h")
    dz = dz.reindex(full)
    dz.index.name = "Datetime"
    dz = dz.interpolate(method="time", limit=6)
    spikes = {}
    for z in ZONES:
        dz[z], spikes[z] = hampel_clean(dz[z])
    return dz, spikes


# ───────────────────────────── 2. features ─────────────────────────────
def build_features(s: pd.Series, name: str) -> pd.DataFrame:
    d = pd.DataFrame({"demand": s})
    d["hour"] = d.index.hour
    d["dayofweek"] = d.index.dayofweek
    d["month"] = d.index.month
    d["is_weekend"] = (d["dayofweek"] >= 5).astype(int)
    d["season"] = d["month"].map(SEASON_MAP)
    d["hour_sin"], d["hour_cos"] = np.sin(2*np.pi*d["hour"]/24), np.cos(2*np.pi*d["hour"]/24)
    d["dow_sin"], d["dow_cos"] = np.sin(2*np.pi*d["dayofweek"]/7), np.cos(2*np.pi*d["dayofweek"]/7)
    d["month_sin"] = np.sin(2*np.pi*(d["month"]-1)/12)
    d["month_cos"] = np.cos(2*np.pi*(d["month"]-1)/12)
    past = d["demand"].shift(1)
    for w in [24, 168]:
        d[f"roll_mean_{w}h"] = past.rolling(w).mean()
        d[f"roll_std_{w}h"] = past.rolling(w).std()
    d["ramp_1h"] = d["demand"].diff(1)
    d["abs_ramp_1h"] = d["ramp_1h"].abs()
    daily = d["demand"].resample("D").agg(["max", "mean"])
    d["PAR_prev_day"] = d.index.normalize().map((daily["max"] / daily["mean"]).shift(1))
    d["zone"] = name
    return d.dropna()


# ───────────────────────────── 3. statistical layer ─────────────────────────────
def statistical_layer(d: pd.DataFrame, ref_end: str):
    """Severity tiers for every hour, with 'normal' learned from data up to ref_end."""
    d = d.copy()
    ref = d.loc[:ref_end]
    prof = ref.groupby(["month", "hour"])["demand"].agg(
        base_mean="mean", base_std="std", base_median="median",
        q1=lambda x: x.quantile(0.25), q3=lambda x: x.quantile(0.75))
    key = pd.MultiIndex.from_arrays([d["month"], d["hour"]])
    d[prof.columns] = prof.reindex(key).values

    d["z_profile"] = (d["demand"] - d["base_mean"]) / d["base_std"]
    d["z_rolling"] = (d["demand"] - d["roll_mean_168h"]) / d["roll_std_168h"]
    iqr = d["q3"] - d["q1"]
    d["iqr_mild"] = ~d["demand"].between(d["q1"] - IQR_MILD*iqr, d["q3"] + IQR_MILD*iqr)
    d["iqr_ext"] = ~d["demand"].between(d["q1"] - IQR_EXT*iqr, d["q3"] + IQR_EXT*iqr)

    peaks = {"P90": ref["demand"].quantile(0.90), "P95": ref["demand"].quantile(0.95),
             "P99": ref["demand"].quantile(0.99), "hist_max": ref["demand"].max()}
    d["above_P95"] = d["demand"] >= peaks["P95"]
    d["above_P99"] = d["demand"] >= peaks["P99"]
    d["new_record"] = d["demand"] > peaks["hist_max"]

    d["dev_MW"] = d["demand"] - d["base_median"]
    ref_dev = (ref["demand"] - d.loc[:ref_end, "base_median"]).abs()
    cap = max(ref_dev.quantile(CAP_PCTL), MIN_CAP_FRAC * ref["demand"].median())
    d["severity_score"] = d["dev_MW"].abs().clip(upper=cap) / cap

    z = d["z_profile"].abs()
    conds = [d["above_P99"] | d["new_record"] | ((z >= Z_CRIT) & d["iqr_ext"]),
             d["above_P95"] | (z >= Z_CRIT) | d["iqr_ext"],
             (z >= Z_WARN) | d["iqr_mild"]]
    d["severity"] = np.select(conds, ["Critical", "Warning", "Watch"], default="Normal")
    peaks["cap_MW"] = cap
    return d, peaks


def year_layer(d: pd.DataFrame, y: int):
    """Statistical layer for year y, judged against year y-1 only (the v3 sliding design)."""
    res, peaks = statistical_layer(d.loc[f"{y-1}-01-01":f"{y}-12-31 23:00"], f"{y-1}-12-31 23:00")
    res = res.loc[str(y)].copy()
    res["P95_ref"], res["P99_ref"] = peaks["P95"], peaks["P99"]
    res["stress"] = res["severity"].isin(["Warning", "Critical"]).astype(int)
    res["above_P95"] = res["above_P95"].astype(int)
    res["iqr_ext"] = res["iqr_ext"].astype(int)
    return res, peaks


def sliding_layer(d: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """v3: each year judged against the PREVIOUS year only (handles demand growth/drift)."""
    out, year_peaks = [], {}
    for y in sorted(set(d.index.year))[1:]:
        res, peaks = year_layer(d, y)
        year_peaks[int(y)] = {k: float(v) for k, v in peaks.items()}
        out.append(res)
    return pd.concat(out), year_peaks


# ───────────────────────────── 4. ML layer ─────────────────────────────
def build_X(d: pd.DataFrame, h: int) -> pd.DataFrame:
    """Features at issue time T for predicting stress at T+h (works for the latest hours too)."""
    X = d[FEATURES + STAT_FEATURES].astype(float).copy()
    tgt = d.index + pd.Timedelta(hours=h)
    X["tgt_hour_sin"] = np.sin(2*np.pi*tgt.hour/24)
    X["tgt_hour_cos"] = np.cos(2*np.pi*tgt.hour/24)
    X["tgt_dow"] = tgt.dayofweek
    X["tgt_is_weekend"] = (tgt.dayofweek >= 5).astype(int)
    prof = d.groupby([d.index.year, "month", "hour"])["base_median"].first()
    X["base_median_tgt"] = prof.reindex(pd.MultiIndex.from_arrays([tgt.year, tgt.month, tgt.hour])).values
    X["gap_to_P95"] = d["P95_ref"] - d["demand"]
    return X


def make_xy(d, h):
    X = build_X(d, h)
    y = d["stress"].shift(-h)
    mask = y.notna() & X["base_median_tgt"].notna()
    return X[mask], y[mask].astype(int)


def split_xy(X, y, h):
    gap = pd.Timedelta(hours=h)
    tr = X.index <= pd.Timestamp(TRAIN_END) - gap
    va = (X.index > pd.Timestamp(TRAIN_END)) & (X.index <= pd.Timestamp(VAL_END) - gap)
    te = X.index > pd.Timestamp(VAL_END)
    return (X[tr], y[tr]), (X[va], y[va]), (X[te], y[te])


def best_threshold(y, p):
    prec, rec, thr = precision_recall_curve(y, p)
    f1 = 2*prec*rec / (prec + rec + 1e-9)
    return float(thr[np.argmax(f1[:-1])]) if len(thr) else 0.5


def tune_fbeta(y, p, beta):
    """Grid-search the threshold that maximises F-beta on the validation year (notebook E5)."""
    from sklearn.metrics import fbeta_score
    ts = np.linspace(0.02, 0.98, 97)                       # same grid as the capstone FX1
    return float(ts[np.argmax([fbeta_score(y, (p >= t).astype(int), beta=beta, zero_division=0) for t in ts])])


def evaluate(y, p, t):
    pred = (p >= t).astype(int)
    one_class = y.nunique() < 2
    return {"PR_AUC": np.nan if one_class else average_precision_score(y, p),
            "ROC_AUC": np.nan if one_class else roc_auc_score(y, p),
            "F1": f1_score(y, pred, zero_division=0),
            "Precision": precision_score(y, pred, zero_division=0),
            "Recall": recall_score(y, pred, zero_division=0)}


def _models(spw: float, n_trees: int):
    """The capstone's models: XGBoost + CatBoost (same hyper-parameters as ML Capstone.ipynb)."""
    from xgboost import XGBClassifier
    from catboost import CatBoostClassifier
    xgb = XGBClassifier(n_estimators=n_trees, learning_rate=0.05, max_depth=4, subsample=0.8,
                        colsample_bytree=0.8, scale_pos_weight=spw, eval_metric="aucpr",
                        early_stopping_rounds=50, tree_method="hist", random_state=42, n_jobs=-1)
    cat = CatBoostClassifier(iterations=n_trees, learning_rate=0.05, depth=4,
                             auto_class_weights="Balanced", eval_metric="PRAUC",
                             early_stopping_rounds=50, random_seed=42, verbose=False)
    return xgb, cat


def train_zone_horizon(d, z, h, n_trees):
    X, y = make_xy(d, h)
    (Xtr, ytr), (Xva, yva), (Xte, yte) = split_xy(X, y, h)
    if ytr.sum() < 10 or yva.sum() < 2:
        return [], None
    spw = (1 - ytr.mean()) / ytr.mean()
    xgb, cat = _models(spw, n_trees)
    xgb.fit(Xtr, ytr, eval_set=[(Xva, yva)], verbose=False)
    cat.fit(Xtr, ytr, eval_set=(Xva, yva))
    fitted = {"xgb": xgb, "cat": cat}
    pv = {"XGBoost": fitted["xgb"].predict_proba(Xva)[:, 1], "CatBoost": fitted["cat"].predict_proba(Xva)[:, 1]}
    pt = {"XGBoost": fitted["xgb"].predict_proba(Xte)[:, 1], "CatBoost": fitted["cat"].predict_proba(Xte)[:, 1]}
    pv["Ensemble"] = (pv["XGBoost"] + pv["CatBoost"]) / 2
    pt["Ensemble"] = (pt["XGBoost"] + pt["CatBoost"]) / 2
    rows = []
    for name in pt:
        t = best_threshold(yva, pv[name])
        fitted[f"thr_{name}"] = t
        if len(yte):
            rows.append({"zone": z, "h": h, "model": name, **evaluate(yte, pt[name], t)})
    t2 = tune_fbeta(yva, pv["Ensemble"], beta=2)               # E5: recall-focused threshold
    fitted["thr_Ensemble_F2"] = t2
    if len(yte):
        rows.append({"zone": z, "h": h, "model": "Ensemble (F2)", **evaluate(yte, pt["Ensemble"], t2)})
        rows.append({"zone": z, "h": h, "model": "Persistence", **evaluate(yte, Xte["stress"].values, 0.5)})
    return rows, fitted


def predict_zone(d, models_z):
    """Ensemble probability + flag for every issue hour, all horizons."""
    P, F, A = {}, {}, {}
    for h in HORIZONS:
        m = models_z.get(h)
        if not m:
            continue
        X = build_X(d, h)
        p = (m["xgb"].predict_proba(X)[:, 1] + m["cat"].predict_proba(X)[:, 1]) / 2
        P[h] = pd.Series(p, index=X.index)
        F[h] = (P[h] >= m.get("thr_Ensemble_F2", m["thr_Ensemble"])).astype(int)   # F2 (recall-focused) flags
        A[h] = d["stress"].shift(-h)
    return pd.DataFrame(P), pd.DataFrame(F), pd.DataFrame(A)


# ───────────────────────────── 5. priority matrix ─────────────────────────────
def longest_run(B):
    arr = np.nan_to_num(np.asarray(B, dtype=float))
    run = best = np.zeros(len(arr))
    for j in range(arr.shape[1]):
        run = (run + 1) * arr[:, j]
        best = np.maximum(best, run)
    return best


def onset_hours(F_rows, P_rows):
    """First horizon whose flag crosses the alert threshold; falls back to the peak horizon (notebook reclassify)."""
    F = np.nan_to_num(np.asarray(F_rows, dtype=float))
    hs = np.asarray(F_rows.columns, dtype=int)
    first = np.where(F.any(axis=1), hs[F.argmax(axis=1)], np.nan)
    peak = P_rows.idxmax(axis=1).astype(int).values
    return np.where(np.isnan(first), peak, first).astype(int)


def daily_outlooks(probs, flags, actual, stress, peakwk, start, end, issue_hour=ISSUE_HOUR):
    rows = []
    for z in probs:
        P, F, A = probs[z], flags[z], actual[z]
        idx = P.index[(P.index > pd.Timestamp(start)) & (P.index <= pd.Timestamp(end)) & (P.index.hour == issue_hour)]
        if not len(idx):
            continue
        rows.append(pd.DataFrame({
            "zone": z,
            "severity_prob": P.loc[idx].max(axis=1).values,
            "expected_hrs": P.loc[idx].sum(axis=1).values,
            "peak_offset_h": P.loc[idx].idxmax(axis=1).astype(int).values,
            "onset_h": onset_hours(F.loc[idx], P.loc[idx]),
            "stress_now": stress[z].reindex(idx).fillna(0).astype(int).values,
            "actual_stress_hrs": A.loc[idx].sum(axis=1, min_count=A.shape[1]).values,
            "actual_longest_run": longest_run(A.loc[idx]),
            "peak_vs_week_%": peakwk[z].reindex(idx).values}, index=idx))
    return pd.concat(rows) if rows else pd.DataFrame()


def classify(df, sev_bins, per_bins):
    df = df.copy()
    df["severity"] = pd.cut(df["severity_prob"], sev_bins, labels=SEV_LABELS).astype(str)
    df["persistence"] = pd.cut(df["expected_hrs"], per_bins, labels=PER_LABELS).astype(str)
    df["priority"] = [PRIORITY[s][PER_LABELS.index(p)] for s, p in zip(df["severity"], df["persistence"])]
    df["action"] = df["priority"].map(PRIORITY_NAME)
    return df


# ───────────────────────────── 5b. scoring any demand (IESO live or manual) ─────────────────────────────
def score_zone(series: pd.Series, z: str, models_z: dict, thresholds: dict | None = None):
    """Re-run features → sliding statistical layer → ensemble for the LAST hour of `series`.

    `series` is hourly MW demand (cleaned history + any new IESO or manually entered hours).
    Returns the outlook row, the T+1…T+24 probabilities and the last 8 days of graded history.
    """
    series = series.dropna().sort_index()
    t = series.index[-1]
    y = t.year
    s = series.loc[pd.Timestamp(f"{y-1}-01-01") - pd.Timedelta(days=8):]
    d = build_features(s, z)
    res, _ = year_layer(d, y)
    p, flags = {}, {}
    for h, m in models_z.items():
        X = build_X(res, h).iloc[[-1]]
        p[h] = float((m["xgb"].predict_proba(X)[:, 1][0] + m["cat"].predict_proba(X)[:, 1][0]) / 2)
        flags[h] = int(p[h] >= m.get("thr_Ensemble_F2", m["thr_Ensemble"]))
    P = pd.Series(p).sort_index()
    Fs = pd.Series(flags).sort_index()
    onset = int(Fs[Fs == 1].index[0]) if (Fs == 1).any() else int(P.idxmax())
    row = {"zone": z, "issued": t, "demand_MW": float(series.iloc[-1]),
           "severity_prob": P.max(), "expected_hrs": P.sum(), "peak_offset_h": int(P.idxmax()), "onset_h": onset,
           "stress_now": int(res["stress"].iloc[-1]), "tier_now": res["severity"].iloc[-1],
           "P95_ref": float(res["P95_ref"].iloc[-1])}
    window = res.loc[t - pd.Timedelta(days=8):, ["demand", "base_median", "P95_ref", "P99_ref", "severity", "stress"]]
    return row, P, window


def score_all(dz: pd.DataFrame, models: dict, sev_bins, per_bins):
    """Score every zone; sev_bins/per_bins are the 3 interior cut-offs saved in meta.json."""
    rows, probs, windows = [], {}, {}
    for z in ZONES:
        if not models.get(z):
            continue
        r, probs[z], windows[z] = score_zone(dz[z], z, models[z])
        rows.append(r)
    board = classify(pd.DataFrame(rows), [-np.inf, *sev_bins, np.inf], [-np.inf, *per_bins, np.inf])
    return board, probs, windows


def fetch_recent_ieso(years_back: int = 1) -> pd.DataFrame:
    """Latest IESO zonal demand (this year + previous), cleaned – enough to score the current hour."""
    y = pd.Timestamp.now().year
    dz, _ = clean(load_raw(y - years_back, y))
    return dz


def load_models(out_dir: str) -> dict:
    import joblib
    return {z: joblib.load(f"{out_dir}/models/{z}.joblib") for z in ZONES
            if os.path.exists(f"{out_dir}/models/{z}.joblib")}


# ───────────────────────────── 6. orchestrator ─────────────────────────────
def run(out_dir="artifacts", fast=False, raw: pd.DataFrame | None = None):
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    n_trees = 250 if fast else 600

    print("1/6 Loading IESO zonal demand…")
    raw = load_raw() if raw is None else raw
    dz, spikes = clean(raw)
    print(f"    {dz.index.min()} → {dz.index.max()}  ({len(dz):,} hours)")

    print("2/6 Features + sliding statistical layer…")
    zone_data = {z: build_features(dz[z], z) for z in ZONES}
    zone_stat, year_peaks = {}, {}
    for z in ZONES:
        zone_stat[z], year_peaks[z] = sliding_layer(zone_data[z])

    print(f"3/6 Training {len(ZONES)} zones × {len(HORIZONS)} horizons ({n_trees} trees)…")
    results, models = [], {z: {} for z in ZONES}
    for z in ZONES:
        for h in HORIZONS:
            rows, fitted = train_zone_horizon(zone_stat[z], z, h, n_trees)
            results += rows
            if fitted:
                models[z][h] = fitted
        print(f"    {z:10s} done ({time.time()-t0:.0f}s)")
    ml_res = pd.DataFrame(results)

    print("4/6 Predicting T+1…T+24 for every hour…")
    probs, flags, actual, peakwk = {}, {}, {}, {}
    for z in ZONES:
        probs[z], flags[z], actual[z] = predict_zone(zone_stat[z], models[z])
        dem = zone_data[z]["demand"]
        fut_max = pd.concat([dem.shift(-h) for h in HORIZONS], axis=1).max(axis=1)
        peakwk[z] = (fut_max / zone_data[z]["roll_mean_168h"] - 1) * 100

    print("5/6 Calibrating the priority matrix on the validation year for every hour of the day…")
    end_all = str(dz.index.max())
    stress = {z: zone_stat[z]["stress"] for z in ZONES}
    q = PRIORITY_QS
    bins, all_out = {}, []
    for ih in ISSUE_HOURS:
        val = daily_outlooks(probs, flags, actual, stress, peakwk, TRAIN_END, VAL_END, ih)
        sb = [-np.inf, *val["severity_prob"].quantile(q), np.inf]
        pb = [-np.inf, *val["expected_hrs"].quantile(q), np.inf]
        bins[ih] = (sb, pb)
        o = classify(daily_outlooks(probs, flags, actual, stress, peakwk, VAL_END, end_all, ih), sb, pb)
        o["issue_hour"] = ih
        all_out.append(o)
    outlooks = pd.concat(all_out)
    sev_bins, per_bins = bins[ISSUE_HOUR]
    # latest available hour (the "live" outlook, even if it isn't 06:00)
    latest = []
    for z in ZONES:
        P, F = probs[z], flags[z]
        t = P.index.max()
        latest.append({"zone": z, "issued": t, "severity_prob": P.loc[t].max(), "expected_hrs": P.loc[t].sum(),
                       "peak_offset_h": int(P.loc[t].idxmax()), "onset_h": int(onset_hours(F.loc[[t]], P.loc[[t]])[0]),
                       "stress_now": int(stress[z].get(t, 0))})
    t_last = probs[ZONES[0]].index.max()
    live = classify(pd.DataFrame(latest), *bins[t_last.hour])

    print("6/6 Exporting artifacts…")
    keep_from = pd.Timestamp(TRAIN_END) - pd.Timedelta(days=7)
    hist_cols = ["demand", "base_median", "P95_ref", "P99_ref", "severity", "stress", "roll_mean_168h"]
    hist = pd.concat({z: zone_stat[z].loc[keep_from:, hist_cols] for z in ZONES}, names=["zone", "Datetime"])
    prob_long = pd.concat({z: probs[z].loc[pd.Timestamp(VAL_END):] for z in ZONES}, names=["zone", "Datetime"])
    prob_long.columns = [f"h{c}" for c in prob_long.columns]
    thr = {z: {h: models[z][h]["thr_Ensemble"] for h in models[z]} for z in ZONES}
    thr_f2 = {z: {h: models[z][h]["thr_Ensemble_F2"] for h in models[z]} for z in ZONES}

    import joblib
    os.makedirs(f"{out_dir}/models", exist_ok=True)
    for z in ZONES:
        joblib.dump({h: {"xgb": m["xgb"], "cat": m["cat"], "thr_Ensemble": m["thr_Ensemble"],
                         "thr_Ensemble_F2": m["thr_Ensemble_F2"]}
                     for h, m in models[z].items()}, f"{out_dir}/models/{z}.joblib", compress=3)
    dz.to_pickle(f"{out_dir}/demand_clean.pkl")
    hist.to_pickle(f"{out_dir}/history.pkl")
    prob_long.to_pickle(f"{out_dir}/probs.pkl")
    outlooks.to_pickle(f"{out_dir}/outlooks.pkl")
    live.to_pickle(f"{out_dir}/live.pkl")
    ml_res.to_pickle(f"{out_dir}/ml_results.pkl")
    with open(f"{out_dir}/meta.json", "w") as f:
        json.dump({"built": str(pd.Timestamp.now()), "data_start": str(dz.index.min()), "data_end": end_all,
                   "train_end": TRAIN_END, "val_end": VAL_END, "issue_hour": ISSUE_HOUR,
                   "sev_bins": [float(x) for x in sev_bins[1:-1]], "per_bins": [float(x) for x in per_bins[1:-1]],
                   "thresholds": thr, "thresholds_f2": thr_f2,
                   "bins_by_issue_hour": {int(k): [[float(x) for x in v[0][1:-1]], [float(x) for x in v[1][1:-1]]]
                                          for k, v in bins.items()}, "year_peaks": year_peaks, "spikes_removed": spikes,
                   "fast_mode": fast, "board_hours": BOARD_HOURS, "priority_qs": PRIORITY_QS}, f, indent=1, default=str)
    print(f"Done in {time.time()-t0:.0f}s → {os.path.abspath(out_dir)}")
    return out_dir


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="artifacts")
    ap.add_argument("--fast", action="store_true")
    a = ap.parse_args()
    run(a.out, a.fast)
