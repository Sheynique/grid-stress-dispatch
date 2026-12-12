# Priority cut-offs at the 45th, 75th and 92nd percentiles, per issue hour

The Severity and Persistence bands that set each zone's priority are split at the 45th, 75th and 92nd percentiles of the 2025 validation year, calibrated separately for each of the 24 issue hours, instead of the 50/75/90th percentiles of the original design. The deployed models and `artifacts/meta.json` (`priority_qs`, `bins_by_issue_hour`) were built this way, so changing the cut-offs means recalibrating and republishing the artifacts. `tests/test_scoring.py` checks that the saved cut-offs match this decision.

**Why 45/75/92 (FX2, ML Capstone KPI notebook, 9 Nov 2026):** FX2 searched 5 × 5 × 5 cut-off combinations (lower 30–50th, middle 55–75th, upper 80–92nd percentile) on 2025 only. The target was P1+P2 event recall ≥ 70% with no more than 10% of zone-outlooks at P1, so crews are not called out for most of the board. No combination met either target (every one put more than 10% at P1), so the search fell back to the combination with the **lowest P1 rate, then the best F1**: 45/75/92, with a 2025 recall of 66.7% and a P1 rate of 10.6%. On the 2026 test year, with one 06:00 board a day, it gave 53.6% event recall, a 5.5% P1 rate and 86.5% P1 precision.

## Considered Options

- **50/75/90th percentiles:** the original v3 design. It was one of the combinations FX2 searched, and the search did not pick it.
- **30/70/92nd percentiles:** what the same FX2 search picks in the later notebook run (ML Capstone, 17 Nov 2026), after the models were retrained: 2025 recall 75.4%, P1 rate 10.2%; 2026 event recall 61.5%, P1 rate 5.5%, P1 precision 85.7% (06:00 board). Not adopted: the MVP pipeline and the deployed artifacts kept 45/75/92.
