# Priority cut-offs at the 30th, 70th and 92nd percentiles, per issue hour

The Severity and Persistence bands that set each zone's priority are split at the 30th, 70th and 92nd percentiles of the 2025 validation year, calibrated separately for each of the 24 issue hours. These are the cut-offs behind every KPI the project reports (event recall 88.4%, P1 precision 89.2%, P1 rate 6.3%, 20 of 22 KPIs met), so the app uses them too. They are stored in `artifacts/meta.json` (`priority_qs`, `bins_by_issue_hour`); `recalibrate_cutoffs.py` recomputes them from the saved models without retraining, and `tests/test_scoring.py` checks the saved values.

**Why 30/70/92 (FX2, ML Capstone notebook, 17 Nov 2026):** FX2 searched 5 × 5 × 5 cut-off combinations (lower 30–50th, middle 55–75th, upper 80–92nd percentile) on 2025 only. The target was P1+P2 event recall ≥ 70% with no more than 10% of outlooks at P1. No combination met both (every one put slightly more than 10% at P1), so the search took the combination with the lowest P1 rate, then the best F1: 30/70/92, with a 2025 recall of 75.4% and a P1 rate of 10.2%. Recomputed from the saved models for the 2026 test year with four boards a day (00/06/12/18), it gives 84.8% event recall, 91.1% P1 precision and a 6.3% P1 share, against 79.9%, 91.1% and 6.2% for 45/75/92. The cost is more P2 outlooks (17.6% instead of 12.0%), so more crews go on standby.

## Considered Options

- **45/75/92nd percentiles:** what the same FX2 search picked in an earlier notebook run (ML Capstone KPI, 9 Nov 2026), before the models were retrained (2025 recall 66.7%, P1 rate 10.6%). The MVP pipeline kept these and the app was deployed with them until 12 Dec 2026, which did not match the reported KPIs. Dropped for 30/70/92: about 5 points more event recall at the same P1 precision.
- **50/75/90th percentiles:** the original v3 design. It was one of the combinations FX2 searched, and the search did not pick it.
