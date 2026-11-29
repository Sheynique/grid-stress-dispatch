"""
Scoring service core (no user interface).

Turns hourly zonal demand into a P1–P4 priority board and a crew plan, using the trained
sliding-threshold XGBoost + CatBoost models saved in `artifacts/`.

Two ways in:
  * IESO refresh – the latest public zonal demand (IESO publishes it once a day, ~08:00).
  * Your own demand – MW per zone for one or more new hours (live meter readings or a what-if),
    appended right after the last real hour.

Used by service.py (Streamlit); the same class could sit behind a FastAPI endpoint later.
"""
from __future__ import annotations

import json

import pandas as pd

import dispatch as dp
import mvp_pipeline as mp

ZONES = list(mp.ZONES)


class ScoringService:
    def __init__(self, artifacts: str = "artifacts"):
        self.artifacts = artifacts
        self.meta = json.load(open(f"{artifacts}/meta.json"))
        self.models = mp.load_models(artifacts)
        if not self.models:
            raise RuntimeError("No trained models in artifacts/models – run the training step first.")
        self.saved = pd.read_pickle(f"{artifacts}/demand_clean.pkl")

    # ── inputs ────────────────────────────────────────────────────────────────
    def history(self, source: str = "saved") -> pd.DataFrame:
        """Hourly MW per zone: the saved training history, or a fresh IESO download."""
        dz = mp.fetch_recent_ieso() if source == "ieso" else self.saved
        start = pd.Timestamp(f"{dz.index.max().year - 1}-01-01") - pd.Timedelta(days=8)
        return dz.loc[start:, ZONES]

    @staticmethod
    def hours_from_values(base: pd.DataFrame, values: dict, n_hours: int = 1) -> pd.DataFrame:
        """MW per zone held for `n_hours`, starting the hour after the last real hour."""
        t0 = base.index.max() + pd.Timedelta(hours=1)
        idx = pd.date_range(t0, periods=int(n_hours), freq="h")
        return pd.DataFrame({z: float(v) for z, v in values.items() if z in ZONES}, index=idx)

    @staticmethod
    def add_hours(base: pd.DataFrame, new: pd.DataFrame) -> pd.DataFrame:
        """Append (or overwrite) hourly rows; a zone left out keeps its last known value."""
        new = new.copy()
        new.index = pd.to_datetime(new.index).floor("h")
        new = new.reindex(columns=ZONES).astype(float)
        out = pd.concat([base[~base.index.isin(new.index)], new]).sort_index()
        out = out[~out.index.duplicated(keep="last")]
        out = out.reindex(pd.date_range(out.index.min(), out.index.max(), freq="h")).ffill()
        out.index.name = "Datetime"
        return out

    @staticmethod
    def parse_upload(name: str, raw: bytes) -> pd.DataFrame:
        """CSV with a Datetime column + one column per zone, or JSON:
        {"Toronto": 7041, ...}  (one new hour)  or  [{"Datetime": "...", "Toronto": 7041, ...}, ...]."""
        if name.lower().endswith(".json"):
            obj = json.loads(raw)
            if isinstance(obj, dict):
                return pd.DataFrame([obj])                      # no Datetime → caller places it after the last hour
            df = pd.DataFrame(obj)
        else:
            from io import BytesIO
            df = pd.read_csv(BytesIO(raw))
        if "Datetime" in df:
            df = df.set_index(pd.to_datetime(df.pop("Datetime")))
        return df

    # ── scoring ───────────────────────────────────────────────────────────────
    def score(self, demand: pd.DataFrame, crews: dict | None = None, lead_hrs: int = 2):
        """Score the LAST hour of `demand` for every zone → (board, crew plan, T+1…T+24 probabilities)."""
        t = demand.index.max()
        bins = self.meta.get("bins_by_issue_hour", {}).get(str(t.hour))
        sev_bins, per_bins = bins if bins else (self.meta["sev_bins"], self.meta["per_bins"])
        board, probs, _ = mp.score_all(demand, self.models, sev_bins, per_bins)
        board["peak_hour"] = board["issued"] + pd.to_timedelta(board["peak_offset_h"].astype(int), unit="h")
        board = board.sort_values(["priority", "severity_prob"], ascending=[True, False]).reset_index(drop=True)
        plan, _ = dp.route_day(board, crews, lead_hrs=lead_hrs)
        return board, plan, probs

    # ── outputs ───────────────────────────────────────────────────────────────
    @staticmethod
    def to_json(board: pd.DataFrame, plan: pd.DataFrame, probs: dict, source: str) -> dict:
        plan_z = plan.set_index("zone")
        zones = []
        for _, r in board.iterrows():
            c = plan_z.loc[r["zone"]]
            zones.append({
                "zone": r["zone"], "priority": r["priority"], "action": r["action"],
                "demand_MW": round(float(r["demand_MW"]), 1),
                "peak_stress_risk": round(float(r["severity_prob"]), 3), "severity": r["severity"],
                "expected_stress_hours": round(float(r["expected_hrs"]), 1), "persistence": r["persistence"],
                "stress_now": bool(r["stress_now"]), "predicted_peak": f"{r['peak_hour']:%Y-%m-%d %H:00}",
                "crew": {k: str(c[k]) for k in ("mode", "status", "crew_from", "ldc", "inspection") if k in c},
                "stress_probability_T1_to_T24": [round(float(p), 3) for p in probs[r["zone"]].values],
            })
        return {"issued": f"{board['issued'].max():%Y-%m-%d %H:00}", "source": source,
                "model": "sliding-threshold XGBoost + CatBoost ensemble (depth 4), F2 alert thresholds",
                "zones": zones}

    @staticmethod
    def to_table(board: pd.DataFrame, plan: pd.DataFrame) -> pd.DataFrame:
        p = plan.set_index("zone")
        t = board[["zone", "priority", "action", "demand_MW", "severity_prob", "severity",
                   "expected_hrs", "persistence", "peak_hour"]].copy()
        t["crew_mode"] = t["zone"].map(p["mode"]) if "mode" in p else "-"
        t["crew_status"] = t["zone"].map(p["status"])
        t["inspection"] = t["zone"].map(p["inspection"])
        return t.rename(columns={"severity_prob": "peak_risk", "expected_hrs": "expected_stress_h"})

