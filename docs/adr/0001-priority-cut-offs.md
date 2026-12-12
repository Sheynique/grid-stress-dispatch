# Priority cut-offs at the 45th, 75th and 92nd percentiles, per issue hour

The Severity and Persistence bands that set each zone's priority are split at the 45th, 75th and 92nd percentiles of the 2025 validation year, calibrated separately for each of the 24 issue hours, instead of the 50/75/90th percentiles of the original design. The deployed models and `artifacts/meta.json` (`priority_qs`, `bins_by_issue_hour`) were built this way, so changing the cut-offs means recalibrating and republishing the artifacts. `tests/test_scoring.py` checks that the saved cut-offs match this decision.

**Why 45/75/92:** chosen in the FX2 experiment of the capstone notebook. _Team: add the FX2 result that favoured these cut-offs over 50/75/90._

## Considered Options

- **50/75/90th percentiles:** the original v3 design, still described in early drafts of the model card. Replaced after FX2.
