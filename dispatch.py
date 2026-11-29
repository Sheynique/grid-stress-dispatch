"""
Rule-based crew & inspection routing (from the capstone's dispatch layer).
Crew counts, travel speeds and LDC mapping are ASSUMED placeholder values –
the app lets you change them in the sidebar.
"""
import numpy as np
import pandas as pd

HUBS = {"Northwest": (48.38, -89.25),   # Thunder Bay
        "Northeast": (46.49, -80.99),   # Sudbury
        "Ottawa":    (45.42, -75.70),
        "East":      (44.23, -76.49),   # Kingston
        "Toronto":   (43.65, -79.38),
        "Essa":      (44.39, -79.69),   # Barrie
        "Bruce":     (44.18, -81.64),   # Kincardine
        "Southwest": (42.98, -81.25),   # London
        "Niagara":   (43.16, -79.24),   # St. Catharines
        "West":      (42.31, -83.04)}   # Windsor

DEFAULT_CREWS = {"Toronto": 3, "Southwest": 2, "Ottawa": 1, "East": 1, "Essa": 1,
                 "Northeast": 1, "Northwest": 1, "Niagara": 1, "West": 1, "Bruce": 1}

ZONE_LDC = {"Toronto": "Toronto Hydro", "Ottawa": "Hydro Ottawa", "Southwest": "London Hydro",
            "West": "ENWIN Utilities", "Northwest": "Synergy North",
            "Northeast": "Greater Sudbury Hydro", "East": "Utilities Kingston",
            "Essa": "Alectra Utilities", "Niagara": "Alectra Utilities", "Bruce": "Westario Power"}

RULES = {
    "P1": dict(crew=True,  action="Dispatch crew – pre-position before peak"),
    "P2": dict(crew=True,  action="Inspection within 12 h – crew on standby"),
    "P3": dict(crew=False, action="Enhanced SCADA monitoring (review every 2 h)"),
    "P4": dict(crew=False, action="Routine operations"),
}
INSPECTION = {
    "Prolonged": "Thermal scan of transformers/feeders; verify cooling; prepare load-transfer plan",
    "Sustained": "Transformer loading & cooling check; confirm switching plan",
    "Short":     "Peak-hour standby at key substations; check protection settings",
    "Brief":     "Standby only; verify SCADA alarms",
}


def travel_table(road_factor=1.25, speed_kmh=90):
    zones = list(HUBS)

    def hrs(a, b):
        (la1, lo1), (la2, lo2) = np.radians(HUBS[a]), np.radians(HUBS[b])
        h = np.sin((la2-la1)/2)**2 + np.cos(la1)*np.cos(la2)*np.sin((lo2-lo1)/2)**2
        return 2 * 6371 * np.arcsin(np.sqrt(h)) * road_factor / speed_kmh

    return pd.DataFrame({a: {b: hrs(a, b) for b in zones} for a in zones}).round(1)


def route_day(board, crews=None, lead_hrs=2, mobilize_hrs=1, max_travel=4, mutual_aid_hrs=2,
              travel=None):
    """Rule-based routing with the two-mode protocol.

    board needs: zone, priority, severity_prob, persistence, issued, peak_hour; optional stress_now, onset_h.
    * Immediate response – stress is already under way at issue time: send the fastest free crew now.
    * Pre-position – stress expected later: the crew must be on site `lead_hrs` before stress ONSET
      (first hour whose probability crosses the alert threshold; falls back to the predicted peak).
    """
    free = dict(crews or DEFAULT_CREWS)
    travel = travel if travel is not None else travel_table()
    zones = list(HUBS)
    day_pr = dict(zip(board["zone"], board["priority"]))
    plan = []
    for _, r in board.sort_values(["priority", "severity_prob"], ascending=[True, False]).iterrows():
        z, pr = r["zone"], r["priority"]
        rule, ldc = RULES[pr], ZONE_LDC[z]
        stress_now = int(r.get("stress_now", 0) or 0)
        peak_lead = (r["peak_hour"] - r["issued"]).total_seconds() / 3600
        onset = r.get("onset_h", np.nan)
        onset = peak_lead if onset is None or pd.isna(onset) else float(onset)
        mode = ("Immediate response" if stress_now else "Pre-position") if rule["crew"] else "-"
        row = {"zone": z, "ldc": ldc, "issued": r["issued"], "priority": pr, "risk_score": round(float(r["severity_prob"]), 3),
               "persistence": r["persistence"], "mode": mode, "onset_hour": r["issued"] + pd.Timedelta(hours=onset),
               "peak_hour": r["peak_hour"], "action": rule["action"],
               "crew_from": "-", "crew_ldc": "-", "response_type": "-", "travel_h": 0.0,
               "arrive_by": pd.NaT, "eta": pd.NaT, "on_time": None, "status": "No crew needed",
               "inspection": INSPECTION.get(str(r["persistence"]), "-") if rule["crew"] else "-"}
        if rule["crew"]:
            cands = []
            if free.get(z, 0) > 0:
                cands.append((z, 0.0, "Own LDC crew"))
            for s in zones:                                       # same LDC, quiet zone
                if s != z and ZONE_LDC[s] == ldc and free.get(s, 0) > 0 and day_pr.get(s) in ("P3", "P4") \
                        and travel.loc[s, z] <= max_travel:
                    cands.append((s, travel.loc[s, z], "Internal transfer"))
            if pr == "P1":                                        # mutual aid, P1 only
                aid = [(s, travel.loc[s, z] + mutual_aid_hrs, "Mutual aid") for s in zones
                       if ZONE_LDC[s] != ldc and free.get(s, 0) > 0 and day_pr.get(s) in ("P3", "P4")
                       and travel.loc[s, z] <= max_travel]
                cands += sorted(aid, key=lambda x: x[1])
            if stress_now:                                        # immediate: fastest crew, no deadline test
                chosen = (*min(cands, key=lambda c: c[1]), None) if cands else None
            else:                                                 # pre-position before onset
                hrs_to_deadline = onset - lead_hrs
                chosen = next(((s, t, k, True) for s, t, k in cands if mobilize_hrs + t <= hrs_to_deadline), None)
                if chosen is None and cands:
                    chosen = (*cands[0], False)
            if chosen:
                s, t, kind, ok = chosen
                free[s] -= 1
                label = kind if kind != "Mutual aid" else f"Mutual aid from {ZONE_LDC[s]}"
                row.update(crew_from=s, crew_ldc=ZONE_LDC[s], response_type=kind, travel_h=round(float(t), 1),
                           on_time=ok, eta=r["issued"] + pd.Timedelta(hours=mobilize_hrs + float(t)),
                           arrive_by=(pd.NaT if stress_now else r["issued"] + pd.Timedelta(hours=onset - lead_hrs)),
                           status=("Respond now – " + label) if stress_now else label + ("" if ok else " (LATE)"))
            else:
                row["status"] = ("ESCALATE – contractor / regional coordination" if pr == "P1"
                                 else "Deferred – no LDC crew free")
        plan.append(row)
    return pd.DataFrame(plan), free


def two_mode_metrics(plans):
    """Notebook reclassify(): P1 split into immediate response vs pre-position, onset-based on-time."""
    p1 = plans[plans.priority == "P1"]
    pre = p1[p1["mode"] == "Pre-position"]
    warn = (pre["onset_hour"] - pre["issued"]).dt.total_seconds() / 3600 if "issued" in pre else pd.Series(dtype=float)
    return pd.Series({
        "P1 zone-days": len(p1),
        "Immediate response %": (p1["mode"] == "Immediate response").mean() * 100 if len(p1) else np.nan,
        "Pre-position cases": len(pre),
        "Pre-position on-time % (onset-based)": pre["on_time"].astype(float).mean() * 100 if len(pre) else np.nan,
        "Median warning time, pre-position (h)": warn.median() if len(warn) else np.nan,
        "Escalations": int(p1.status.str.startswith("ESCALATE").sum()),
    }).round(1)
