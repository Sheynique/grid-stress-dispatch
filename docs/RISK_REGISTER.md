# Risk register

Likelihood and impact: L = low, M = medium, H = high.

| # | Risk | Type | L | I | Mitigation in the build | Scope decision |
|---|---|---|---|---|---|---|
| R1 | Users read "stress" as equipment overload, but it only means unusual demand for the zone | Interpretation | M | H | Definitions on the backtest page and in the data card; the briefing calls itself "a draft – the board is the source of truth" | No asset-condition claims |
| R2 | A missed stress event (false negative) leaves a zone without a crew | Model | M | H | F2-tuned alert thresholds favour recall; 4 boards a day + P1/P2 escalation; event recall 88.4% | Human supervisor decides |
| R3 | Too many false alarms waste crews and erode trust | Model | M | M | P1 dispatch keeps high precision (89.2%); P2 and P3 trigger only standby or monitoring | Accepted trade-off, documented |
| R4 | Threshold drift: demand level shifts make the stress definition stale | Data / model | H | M | Sliding thresholds re-learned yearly from the previous year | Re-learn each January |
| R5 | Uneven performance across zones (e.g. Northwest at T+12, F1 0.263) | Fairness / subgroup | M | M | Per-zone results published in the model card; zones are never compared on raw MW | Disclosed; no zone-ranking claims |
| R6 | The LLM briefing invents a number, time, zone or priority | LLM | M | H | Deterministic validator rejects the draft → template shown; 21 labelled tests; real run: 0 invented facts in 15 drafts | LLM never computes decisions |
| R7 | The LLM adds an unverifiable cause (e.g. "due to cold weather") | LLM | L | M | Instruction forbids causes; known gap in the validator (test L06) | Disclosed in the task card |
| R8 | The LLM service is down, the quota is hit, or credentials fail | Availability | M | L | Any failure → template briefing, labelled on the page | App fully usable with no LLM |
| R9 | IESO site unavailable or format change | Data | L | M | Error message; Saved history mode still works | — |
| R10 | Credential leak (API key, service account) | Security | L | H | No keys in code or repo; Vertex uses service-account ADC; the API key lives only in the Cloud Run setting | `.gitignore` excludes env files |
| R11 | Misuse of the public dashboard to trigger real dispatch | Misuse | L | M | The app only recommends; no connection to any operational system; assumed crew data is labelled | No automation |
| R12 | Assumed crew counts or travel times are taken as real | Interpretation | M | M | Labelled "assumed values" on the crew table and in the data card | Placeholders until a utility supplies data |
| R13 | Cloud costs (Vertex AI per-token billing, Cloud Run) | Cost | L | L | Briefings cached for 1 h; Cloud Run scales to zero; local run is free | Cloud is optional (contract §11) |
| R14 | Dependency drift breaks model loading (seen with xgboost 3.4.1) | Reproducibility | M | H | All direct dependencies pinned; xgboost locked at 3.2.0 | Re-save models with `save_model` if upgrading |

No personal, clinical, financial or otherwise sensitive data is used, so written approval for sensitive data (contract §4) is not required.
