# Model / solution card – Zone stress forecaster and priority board

## Task

For each of 10 IESO transmission zones, predict whether each of the next 24 hours will be a **stress hour**. A stress hour is one graded Warning or Critical against that zone's own month-hour baseline from the previous year. The predictions are then turned into a P1–P4 priority and a crew plan.

## Method

| Layer | What it does |
|---|---|
| Statistical layer (label) | Month-hour baseline from the previous year (sliding). Warning: above P95, \|z\| ≥ 3 or outside the 3 × IQR fence. Critical: above P99, a record, or \|z\| ≥ 3 *and* outside the 3 × IQR fence |
| ML layer | Per zone and horizon (T+1 … T+24, direct multi-horizon): XGBoost (600 trees, depth 4) + CatBoost (600 iterations, depth 4), class-weighted, early-stopped on 2025. The two probabilities are averaged into an ensemble |
| Alert threshold | Tuned on 2025 for **F2** (recall weighted 2×), because missing an event costs more than a standby call |
| Priority matrix (v3) | Severity (peak probability, next 24 h) × persistence (expected stress hours); cut-offs at the 45/75/92nd percentiles of 2025, calibrated separately for each issue hour (see `docs/adr/0001-priority-cut-offs.md`) |
| Crew routing | Written rules: P1 dispatch (respond now or pre-position 2 h before onset), P2 inspection within 12 h, P3 SCADA review, P4 routine |

Features: 19 hourly features per zone plus 7 statistical and 6 target-hour features (see the data card). Only past data is used, so nothing leaks from the predicted hour.

## Baselines

- **Persistence:** "stress now = stress at T+h". This is the relevant operational baseline.
- **Random:** PR-AUC equal to the stress rate. Used to compute lift.

## Results (2026 test year, never used for tuning)

| Horizon | PR-AUC ensemble (sliding) | Lift over random | Gain over persistence | F1 ensemble | F1 persistence |
|---|---|---|---|---|---|
| T+1 | 0.876 | 10.9× | +0.228 | 0.80 | ≈ 0.79 |
| T+6 | 0.553 | 6.9× | +0.374 | 0.53 | 0.34 |
| T+12 | 0.475 | 5.9× | +0.341 | 0.47 | 0.24 |
| T+24 | 0.493 | 6.1× | +0.175 | 0.51 | ≈ 0.51 |

**What improved:** the models add the most in the planning window (T+3 to T+12), where persistence collapses.
**What did not:** at T+1 and T+24, persistence is about as good, because stress repeats on the daily cycle.

Operating setup (4 boards a day + confirmed P1/P2 escalations): event recall 88.4%, P1 precision 89.2%, median warning 21 h, 2.9 escalations a day. It meets **20 of 22 KPIs**; F1 T+6 (0.463 vs ≥ 0.50) and dispatch hit rate (69.1% vs ≥ 70%) are near misses.

## Mathematical justification (contract §4)

- **F2 vs F1:** F_β = (1+β²)·P·R / (β²·P + R). With β = 2, recall is treated as twice as important as precision. F2 tuning raised T+6 recall from 0.626 to 0.757 at the cost of precision (0.499 → 0.348). That's the right trade when a missed event is costlier than a standby call.
- **Lift over random** = PR-AUC ÷ stress rate. It is used because raw PR-AUC falls when stress becomes rarer (≈ 16% → ≈ 8% of hours under sliding thresholds).
- **Robust statistics:** the Hampel filter (median ± 5 robust SD) and IQR fences resist the very outliers they detect.
- **Spearman correlation** test: CatBoost's edge was not explained by zone size or variability (ρ = −0.59 and 0.36, p > 0.05).

## Failure analysis

- **Weakest zones:** Northwest at T+12 (recall 0.271, F1 0.263) and West (F1 0.391 at T+12).
- **Example:** Toronto at T+6 caught 364 stress hours, missed 117 and raised 139 false alarms (recall 0.757, precision 0.724).
- **Clustering:** about 79% of stress events follow stress in the previous 24 h, so part of the long warning times reflects multi-day clusters, not fresh predictions.
- **Threshold drift:** fixed 2022–2024 thresholds flagged up to 27.7% of 2026 hours as stress. Sliding thresholds fixed this (6–10%), but each yearly re-learn depends on the previous year being representative.

## Intended use and limits

- **For:** ranking zones for attention and planning crews a shift ahead, with a human supervisor deciding.
- **Not for:** equipment protection, automatic dispatch, or claims about asset condition (there's no asset data).

## Reproducibility

Code: `mvp_pipeline.py` (training and scoring), `scoring_service.py`, `dispatch.py`. Trained models are in `artifacts/`. Dependencies are pinned in `requirements.txt`; xgboost must stay at 3.2.0 to load the saved models. Report figures come from the ML Capstone notebook (cells cited in the Data Pipeline Report).
