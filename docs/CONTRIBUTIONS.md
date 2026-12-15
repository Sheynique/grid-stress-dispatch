# Contribution record – Grid Stress & Maintenance Dispatch Assistant

Draft of 12 Dec 2026. Each member edits their own rows and writes their own reflection, then commits under their own Git name (contract §9 "Contribution record", §10.2 "Verifiable contribution").

## Team and roles

The repository at github.com/Sheynique/grid-stress-dispatch is the verifiable record.

| Member | Role | Main responsibilities |
|---|---|---|
| Sheynique Sam | Technical lead, repository owner | Data pipeline, ML models, priority and crew rules, app and API, LLM briefing, deployment, technical documents, test harness |
| Victor Okwueze | QA and presentation lead | QA dry run of the open cases (QA-02, 05, 06, 07, 13) and the final presentation and demo script, as assigned in the 29 Nov 2026 handoff note. **[TO FILL: anything else you did]** |

## Contributions by deliverable

Each row names who did the work and where it can be checked. Correct any row that is wrong.

| Deliverable | Who | Verifiable evidence |
|---|---|---|
| Gate 0–1 project definition and presentation | Sheynique Sam, Victor Okwueze **[TO CONFIRM: each member's part]** | *Ontario_Grid_Gate0_Revised 2.pptx*: created by Sheynique Sam 3 Oct 2026, last revised by Victor Okwueze 6 Nov 2026 |
| Data cleaning, stress labels, ML ensemble, backtest | Sheynique Sam, reviewed by Victor Okwueze | `mvp_pipeline.py`, ML Capstone notebook, initial commit 29 Nov 2026 |
| Priority matrix and crew routing | Sheynique Sam | `dispatch.py`, `scoring_service.py`; ADR 0001 |
| Streamlit app, risk map, REST API | Sheynique Sam | `service.py`, `api.py` |
| LLM shift briefing, validator, 21 labelled tests | Sheynique Sam | `briefing.py`, `LLM_TASK_CARD.md`, `tests/test_briefing.py` |
| Cloud Run deployment | Sheynique Sam | `deploy.ps1`, commit 29 Nov 2026 |
| Data card, model card, risk register, architecture, QA plan | Sheynique Sam | `docs/` |
| Test harness (45 tests), API input limits, live check | Sheynique Sam | 12 Dec 2026 commits, pull requests 1–4 |
| Cut-off recalibration to 30/70/92 | Sheynique Sam | `recalibrate_cutoffs.py`, ADR 0001, PR 2 |
| QA rerun (QA-01, 03, 04, 08, 10, 11) | Sheynique Sam | `tests/evidence/qa_ui_rerun_20261212.md`, PR 2 and PR 3 |
| Licences, IESO notice, defect D8 fix | Sheynique Sam | `THIRD_PARTY_LICENSES.md`, `docs/DATA_CARD.md`, PR 4 |
| QA dry run of QA-02, 05, 06, 07, 13 | Victor Okwueze | **[TO FILL: commit or PR link]** |
| Final presentation and demo script | Victor Okwueze, reviewed by Sheynique Sam | `docs/PRESENTATION.md`, **[TO FILL: commit or PR link]** |
| Charter, executive report | Sheynique Sam, reviewed by Victor Okwueze | `docs/CHARTER.md`, `docs/EXECUTIVE_REPORT.md` |

## Generative AI use

Generative AI helped write code, documents and tests; every decision it touched was made or approved by the team, and every result was checked by running the tests or the app (contract §12.6).

| Tool | What it helped with | What the team decided or checked |
|---|---|---|
| Claude (Anthropic) in Claude Code | Dashboard redesign, risk map, LLM briefing and validator, deployment fixes, draft technical documents | Reviewed the code and ran the app before each commit |
| Claude (Anthropic) in Claude Code | Test harness, API input limits, glossary, ADR 0001, cut-off recalibration script, licence list, D8 fix, IESO notice, QA rerun evidence | Chose the glossary terms, the 30/70/92 cut-offs, the API limits and the late-crew rule; 45 tests and a 6-step live check pass |
| Claude (Anthropic) | Drafts of the final charter, executive report, presentation and this record | Team to review every figure against the repository and edit before submitting |
| Google Gemini (in the app) | Writes the shift briefing at run time | A deterministic validator checks every figure; the template is shown on any mismatch |
| **[TO FILL: any other AI tool a member used]** | | |

The individual reflections below are each member's own words, written without AI.

## Individual reflections

Each member writes their own reflection here, in their own words; the contract grades it with the individual defense. About 150–250 words each. Suggested prompts:

- What did I build or decide, and how can someone check it?
- What was hardest, and what did I learn from it (for example the F2 trade-off, the cut-off mismatch or defect D8)?
- What would I do differently with more time?
- What did I check myself in AI-assisted work, and what did I change?

### Sheynique Sam

**[TO FILL: reflection]**

### Victor Okwueze

**[TO FILL: reflection]**
