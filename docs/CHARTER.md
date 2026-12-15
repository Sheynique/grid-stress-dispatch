# Final project charter – Grid Stress & Maintenance Dispatch Assistant

Final version, 15 Dec 2026 · Sheynique Sam, Victor Okwueze · Professor Marcos Bittercourt

## Project summary

The assistant tells a dispatch supervisor, at each shift handover, which of Ontario's 10 IESO transmission zones need a crew in the next 24 hours, ranked P1 (act now) to P4 (routine).

| Field | Value |
|---|---|
| Course | AIDI 1003 Capstone Term I, Durham College |
| Team | Sheynique Sam; Victor Okwueze |
| Professor | Marcos Bittercourt |
| Stakeholder | Dispatch and maintenance supervisor at a local distribution company (LDC), working shift handovers at 00:00, 06:00, 12:00 and 18:00 |
| Decision improved | Which zones get a crew, a standby call or monitoring during the next 24 hours |
| Repository | github.com/Sheynique/grid-stress-dispatch |
| Charter version | Final, 15 Dec 2026; supersedes the Gate 0–1 project definition (*Ontario_Grid_Gate0_Revised 2*, created 3 Oct 2026, last revised 6 Nov 2026) |
| Gate 0–1 definition | Project: *Ontario Electricity Grid Asset Stress & Dispatch Assistant*. Stakeholder: Grid Operations Manager at Hydro One / IESO. Data: IESO PUB_DemandZonal. Task: predict stressed zones, rank severity against each zone's historical baseline, recommend crew deployment. Major risk: defining "high stress" without utility failure logs. Open question: how to prioritise competing zones when crews are limited |
| Gate 0–1 decision | Approved, 8 Oct 2026 |

**Problem.** Supervisors plan crews from yesterday's demand and experience. Unusual demand in a zone ("stress") is hard to see a shift ahead, so crews arrive late or are sent where nothing happens.

**Harm of a poor decision.** A missed stress event leaves a zone without a crew when equipment is most loaded. Too many false alarms waste crew hours and erode trust in any alert.

## Objectives and outcomes

The final operating setup meets 20 of 22 KPIs on the 2026 test year (1 Jan – 15 Nov 2026), which was never used for tuning.

| Outcome | Success measure | Target | Result |
|---|---|---|---|
| Catch stress events | Event recall, P1 + P2 | ≥ 70% | 88.4% |
| P1 alerts are worth a crew | P1 precision | ≥ 60% | 89.2% |
| Warn early enough to plan | Median warning time | ≥ 4 h | 21 h |
| Beat the operational baseline | Skill vs persistence, T+12 | ≥ 2× | 3.55× |
| Keep alerts rare | P1 alert rate | 5–10% | 6.3% |
| Keep crews usable | Escalations per day | ≤ 3 | 2.9 |
| Balance recall and precision | F1, T+6 | ≥ 0.50 | 0.463 (near miss) |
| Send crews where stress happens | Dispatch hit rate | ≥ 70% | 69.1% (near miss) |

**Primary metric.** Event recall, because a missed event costs more than a standby call; alert thresholds are tuned for F2, which weights recall twice as much as precision. The full 22-KPI scorecard is on the app's 2026 backtest page.

## Approved scope

One decision, one data source, one user flow: from IESO's public hourly zonal demand to a P1–P4 board with a crew plan and a checked shift briefing.

**In scope**

- **Data:** IESO PUB_DemandZonal, hourly, 10 zones, 2022 to the latest published day.
- **ML core:** per zone and horizon (T+1 to T+24), an XGBoost + CatBoost ensemble predicting stress hours, compared with persistence and random baselines.
- **Priority and crews:** a severity × persistence matrix gives P1–P4; written rules assign crews or escalate.
- **LLM:** a shift briefing written from the board only, checked by a deterministic validator, with a template fallback.
- **Application:** a Streamlit app run with one command, without editing code; an optional REST API.

**Out of scope**

- Real-time SCADA or meter feeds, asset ratings and weather inputs.
- Automatic dispatch or any action in an external system: the app only recommends.
- User accounts or sign-in on the dashboard.

**Requirements tested by the QA plan.** The Gate 0–1 definition set the decision task; these numbered requirements were set out in this final charter, and each is tested by the QA plan (`docs/QA_PLAN.md`).

| ID | Requirement |
|---|---|
| REQ-1 | Produce a P1–P4 board for all 10 zones from the latest public IESO data, without editing code |
| REQ-2 | Every P1 zone gets a crew assignment or an explicit escalation |
| REQ-3 | Users can score their own demand values (what-if) |
| REQ-4 | Invalid input and data outages are handled without crashing |
| REQ-5 | Every percentage, time, priority and zone in the LLM briefing matches the board, or the template briefing is shown |
| REQ-6 | The app works with no LLM, and shows which briefing is used |
| REQ-7 | Results are communicated visually: map, charts and KPI scorecard |

## Scope changes

No change widened the core decision or data source; most narrowed risk or fixed a mismatch. Contract §16 says material changes need professor approval, so the last column shows which ones to confirm.

| Date | Change | Reason | Professor approval |
|---|---|---|---|
| 12 Dec 2026 | IESO downloads retried 3 times; a failed year raises an error instead of being skipped (defect D8) | A dropped connection made the board show last year's data | Not needed (fix) |
| 12 Dec 2026 | IESO copyright notice shown in the app | Required by the IESO Terms of Use | Not needed (compliance) |
| 12 Dec 2026 | Priority cut-offs set to the 30/70/92nd percentiles (ADR 0001) | The deployed 45/75/92 did not match the cut-offs every reported KPI used | Inform |
| 12 Dec 2026 | API input limits (0 MW to 3× the zone record, 1–168 hours); IESO outage returns 502 | Invalid input and outages are handled without crashing (REQ-4) | Not needed (fix) |
| 12 Dec 2026 | Automated test harness (45 tests) and live check of the deployed API | Contract §9 asks for tests in the repository | Not needed |
| Before 29 Nov 2026 | Report-style dashboard, risk map, KPI scorecard and backtest page | Communicate findings, not only charts (REQ-7) | Inform |
| Before 29 Nov 2026 | LLM shift briefing on Gemini via Vertex AI, signed in with the service account instead of an API key | The organisation's policy blocks API keys | **Confirm**: Vertex AI is billed per token (fractions of a cent per briefing); the free route is Ollama or the template |
| Before 29 Nov 2026 | Public deployment on Google Cloud Run | Optional sharing; the local run stays the main path | **Confirm**: optional cloud cost (contract §11) |
| 6–29 Nov 2026 | Name changed from *Ontario Electricity Grid Asset Stress & Dispatch Assistant* to *Grid Stress & Maintenance Dispatch Assistant* | The data has no asset ratings or condition, so "asset" overstated what the app can say | Inform |
| 6–29 Nov 2026 | Stakeholder narrowed from a Grid Operations Manager at Hydro One / IESO to the dispatch and maintenance supervisor at a local distribution company | Crew dispatch at shift handover is the LDC supervisor's decision; the IESO runs the market and the grid, not maintenance crews | **Confirm** |
| 6–29 Nov 2026 | "Thermal and capacity stress" redefined as unusual demand for the zone, compared with its own month-hour baseline; no equipment-overload claims | Resolves the Gate 0–1 major risk: there are no failure logs, so stress is set by statistical thresholds (P95, z-score, IQR fence) | Inform |
| 6–29 Nov 2026 | Gate 0–1 open question answered: competing zones are ranked by the P1–P4 matrix (severity × persistence); with limited crews, P1 gets mutual aid or escalates and P2 is deferred | Same task as approved, now made explicit and testable (REQ-2) | Not needed (as approved) |
| **[TO FILL: date]** | **[TO FILL: any other change since Gate 0–1 that is missing, e.g. from the Gate 2 diagram]** | | |

## Data, tools, risks and deliverables

**Data.** IESO public report PUB_DemandZonal, hourly demand in MW for 10 zones, 1 Jan 2022 onward; 427,200 zone-hours to 15 Nov 2026; 99.998% complete after cleaning. Licence: IESO website Terms of Use, with their notice on every reproduction. No personal or sensitive data. Main limitation: demand only, so "stress" means unusual demand for the zone, not equipment overload. Splits by time: train 2022–2024, validate 2025, test 2026.

**Tools and fallbacks.** Python, pandas, XGBoost, CatBoost, Streamlit and FastAPI, all free. If the LLM fails, a template briefing is shown. If IESO is down, Score my demand → Saved history still works.

**Top risks** (full list: `docs/RISK_REGISTER.md`)

| Risk | Mitigation |
|---|---|
| A missed stress event leaves a zone without a crew | F2-tuned thresholds, 4 boards a day plus P1/P2 escalation; event recall 88.4% |
| The LLM briefing invents a number, time or zone | Deterministic validator; any mismatch shows the template; 0 invented facts in 15 real drafts |
| "Stress" is read as equipment overload | Definition on the page and in the data card; no asset-condition claims |
| Assumed crew counts are taken as real | Labelled as assumed values in the app and the data card |

**Deliverables.** Repository with tests and licences · as-built architecture (`docs/ARCHITECTURE.md`) · run README · this charter · data card · model card · LLM task card · the application (local and Cloud Run) · QA plan and evidence · executive report · presentation · contribution record.

**AI disclosure (contract §12.6).** This charter was drafted with Claude (Anthropic) from the project's repository documents and reviewed by the team.

> Copyright © 2004-2026 Independent Electricity System Operator, all rights reserved. This information is subject to the Terms of Use set out in the IESO's website (www.ieso.ca)
