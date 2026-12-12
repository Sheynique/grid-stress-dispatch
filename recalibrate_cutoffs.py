"""
Recalibrate the priority cut-offs from the SAVED models, without retraining (ADR 0001).

Rebuilds the sliding statistical layer from artifacts/demand_clean.pkl, predicts T+1…T+24 for
every hour with the saved models, then splits the 2025 validation outlooks at the chosen
quantiles for each issue hour, exactly as step 5 of mvp_pipeline.run() does.

    python recalibrate_cutoffs.py --check            # recompute at the current quantiles, must match meta.json
    python recalibrate_cutoffs.py --qs 0.30 0.70 0.92 --compare           # show the effect, write nothing
    python recalibrate_cutoffs.py --qs 0.30 0.70 0.92 --write             # update artifacts/meta.json

--compare prints, for the 2026 test year at the published board hours (00/06/12/18):
P1 share, P1 precision (P1 outlooks followed by >= 3 stress hours) and event recall
(stress events of >= 3 h preceded within 24 h by a P1/P2 outlook for that zone).
"""
from __future__ import annotations

import argparse
import json
import time

import numpy as np
import pandas as pd

import mvp_pipeline as mp

MIN_HRS = 3


def predictions(art: str):
    dz = pd.read_pickle(f"{art}/demand_clean.pkl")
    models = mp.load_models(art)
    probs, flags, actual, peakwk, stress = {}, {}, {}, {}, {}
    for z in mp.ZONES:
        d = mp.build_features(dz[z], z)
        st, _ = mp.sliding_layer(d)
        probs[z], flags[z], actual[z] = mp.predict_zone(st, models[z])
        fut_max = pd.concat([d["demand"].shift(-h) for h in mp.HORIZONS], axis=1).max(axis=1)
        peakwk[z] = (fut_max / d["roll_mean_168h"] - 1) * 100
        stress[z] = st["stress"]
        print(f"    {z:10s} predicted")
    return dz, probs, flags, actual, peakwk, stress


def calibrate(pred, qs):
    dz, probs, flags, actual, peakwk, stress = pred
    end_all = str(dz.index.max())
    bins, test = {}, []
    for ih in mp.ISSUE_HOURS:
        val = mp.daily_outlooks(probs, flags, actual, stress, peakwk, mp.TRAIN_END, mp.VAL_END, ih)
        sb = [-np.inf, *val["severity_prob"].quantile(qs), np.inf]
        pb = [-np.inf, *val["expected_hrs"].quantile(qs), np.inf]
        bins[ih] = (sb, pb)
        if ih in mp.BOARD_HOURS:
            o = mp.classify(mp.daily_outlooks(probs, flags, actual, stress, peakwk, mp.VAL_END, end_all, ih), sb, pb)
            test.append(o)
    return bins, pd.concat(test)


def test_kpis(test: pd.DataFrame, stress: dict) -> dict:
    p1 = test["priority"] == "P1"
    hit = test["actual_stress_hrs"] >= MIN_HRS
    covered = []
    for z, s in stress.items():
        s = s.loc[pd.Timestamp(mp.VAL_END):]
        start = (s == 1) & (s.shift(1) == 0)
        lasts = s.rolling(MIN_HRS).min().shift(-(MIN_HRS - 1)) == 1
        alerts = test[(test["zone"] == z) & test["priority"].isin(["P1", "P2"])].index
        for tau in s.index[start & lasts]:
            covered.append(((alerts > tau - pd.Timedelta(hours=24)) & (alerts <= tau)).any())
    return {"P1 share %": p1.mean() * 100, "P1 precision %": hit[p1].mean() * 100,
            "Event recall P1+P2 %": np.mean(covered) * 100, "Stress events": len(covered),
            "Outlooks": len(test)}


def as_meta(bins):
    return {str(k): [[float(x) for x in v[0][1:-1]], [float(x) for x in v[1][1:-1]]] for k, v in bins.items()}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--art", default="artifacts")
    ap.add_argument("--qs", type=float, nargs=3)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--compare", action="store_true")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()

    meta_path = f"{a.art}/meta.json"
    meta = json.load(open(meta_path))
    old_qs = meta["priority_qs"]
    t0 = time.time()
    print("Predicting with the saved models (no retraining)…")
    pred = predictions(a.art)

    if a.check:
        bins, _ = calibrate(pred, old_qs)
        saved = meta["bins_by_issue_hour"]
        diff = max(abs(x - y) for h in saved for new, old in zip(as_meta(bins)[h], saved[h]) for x, y in zip(new, old))
        print(f"Recomputed {old_qs} vs meta.json: largest difference {diff:.2e}")
        raise SystemExit(0 if diff < 1e-6 else 1)

    new_qs = a.qs
    bins_new, test_new = calibrate(pred, new_qs)
    if a.compare:
        _, test_old = calibrate(pred, old_qs)
        k = pd.DataFrame({f"{old_qs}": test_kpis(test_old, pred[5]), f"{new_qs}": test_kpis(test_new, pred[5])})
        print("\n2026 test year, boards at 00/06/12/18:\n" + k.round(1).to_string())
        print("\nPriority mix (% of outlooks):")
        mix = pd.DataFrame({f"{old_qs}": test_old["priority"].value_counts(normalize=True),
                            f"{new_qs}": test_new["priority"].value_counts(normalize=True)}).sort_index()
        print((mix * 100).round(1).to_string())
    if a.write:
        meta["priority_qs"] = list(new_qs)
        meta["bins_by_issue_hour"] = as_meta(bins_new)
        meta["sev_bins"] = [float(x) for x in bins_new[mp.ISSUE_HOUR][0][1:-1]]
        meta["per_bins"] = [float(x) for x in bins_new[mp.ISSUE_HOUR][1][1:-1]]
        meta["recalibrated"] = str(pd.Timestamp.now())
        with open(meta_path, "w") as f:
            json.dump(meta, f, indent=1, default=str)
        print(f"Wrote {meta_path} with priority_qs={list(new_qs)}")
    print(f"Done in {time.time() - t0:.0f}s")
