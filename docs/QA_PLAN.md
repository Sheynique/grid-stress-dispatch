# QA plan – acceptance tests (contract §13.1)

**Precondition for all tests:** app installed and started as in `README.md` (`streamlit run service.py`) and opened at http://localhost:8501, unless the test says otherwise. Internet access is needed for the IESO download.
**Test data:** live IESO PUB_DemandZonal, the saved history in `artifacts/`, and the files in `tests/qa_inputs/` (see its README).
**Automated checks:** `python -m pytest tests -v` (see README "Tests"). An automated pass is recorded as evidence for the team's dry run; the professor's own run is still recorded in the Observed result column.

## Requirements under test

_Team: align these IDs with the approved charter._

| ID | Requirement |
|---|---|
| REQ-1 | Produce a P1–P4 board for all 10 zones from the latest public IESO data, without editing code |
| REQ-2 | Every P1 zone gets a crew assignment or an explicit escalation |
| REQ-3 | Users can score their own demand values (what-if) |
| REQ-4 | Invalid input and data outages are handled without crashing |
| REQ-5 | Every percentage, clock time, priority and zone in the LLM briefing matches the board; a briefing that breaks this is replaced by the template briefing. Added causes (e.g. "due to cold weather") are not detected (D2, test L06) |
| REQ-6 | The app works with no LLM (template fallback), and the page shows which one is used |
| REQ-7 | Results are communicated visually (map, charts, KPI scorecard) |

## Test cases

Status: Passed · Failed · Blocked · Passed with limitation · **Not yet run**.
Observed results marked "dry run 2026-11-29" were recorded during development, not by the professor.

| ID | Req | Steps | Input | Expected result | Observed result | Status | Evidence |
|---|---|---|---|---|---|---|---|
| QA-01 **Main flow** | REQ-1 | Start the app; wait for **Today's board** | None | Caption "IESO zonal demand available up to …"; headline sentence; four P1–P4 tiles whose counts add up to 10 | Rerun 2026-12-12 (Cloud Run, 30/70/92): data to Thu 10 Dec 2026 23:00; "No zone needs a crew now; West and Northeast should prepare for an inspection"; tiles 0/2/4/4 = 10. Earlier dry run 2026-11-29 (45/75/92): tiles 1/1/3/5 | Passed | Screenshot; `tests/evidence/qa_ui_rerun_20261212.md` |
| QA-02 Refresh | REQ-1 | Click **Pull latest IESO data** | Click | Spinner "Downloading IESO zonal demand…", then the board reloads with the same or newer "available up to" time | — | Not yet run | |
| QA-03 **ML output** | REQ-1 | In the crew table, read Severity and Persistence for the top zone; find that cell in the priority matrix | Top row | The zone's Priority equals the matrix cell's P-code, and the zone name appears in that cell | Rerun 2026-12-12: top zone West, High × Sustained → P2 cell, shows "West" and "Northeast"; all 10 zones in the cell of their priority | Passed | Screenshot; `tests/evidence/qa_ui_rerun_20261212.md` |
| QA-04 **Stakeholder key requirement** | REQ-2 | Look at the crew column for every P1 zone | Board | Each P1 zone shows a crew ("Own LDC crew", "Internal transfer", "Mutual aid…") or "ESCALATE – contractor / regional coordination"; never "No crew needed" | Rerun 2026-12-12: today's live board has no P1, so checked on Score my demand → Saved history (issued 2026-11-18 00:00): Bruce P1 and Northwest P1 → "Respond now – Own LDC crew"; P3/P4 zones "No crew needed". Automated: `test_scoring.py` (crew escalation, late crew) | Passed | Screenshot; pytest output; `tests/evidence/qa_ui_rerun_20261212.md` |
| QA-05 What-if scoring | REQ-3 | Sidebar → **Score my demand** → Saved history → set Toronto **Your MW** to 12000 → **Score** | Toronto = 12000 MW, 1 hour | Board appears below; Toronto's Peak risk is higher than in a run with the unchanged value | Automated 2026-12-12: `test_scoring.py::test_what_if_higher_demand_raises_risk` passed (same hour scored with Toronto unchanged vs 12000 MW). UI not yet run | Passed with limitation (UI not yet run) | pytest output |
| QA-06 **Invalid input** | REQ-4 | Score my demand → **Upload CSV / JSON** → upload a file with text in the MW columns | `tests/qa_inputs/bad.csv` (e.g. `Datetime,Toronto` / `abc,xyz`) | Red message "Couldn't read the file (…)"; the page keeps working; typed values still score | Automated 2026-12-12: `test_qa_inputs.py::test_bad_csv_cannot_be_read` passed (the file fails to parse, which is the path that shows the message). UI not yet run | Passed with limitation (UI not yet run) | pytest output |
| QA-07 **Error condition** | REQ-4 | Disconnect from the internet; restart the app; open Today's board; then Score my demand → Saved history → Score | Network off | Today's board: "Couldn't download IESO data (…)". Score my demand with Saved history still returns a board | Automated 2026-12-12 (API, simulated outage): `/score/ieso` and `/score` with `base: ieso` return 502 "IESO refresh failed"; saved-history scoring still works. UI not yet run | Passed with limitation (UI not yet run) | pytest output |
| QA-08 **LLM output** | REQ-5 | Configure an LLM (README, optional section); open Today's board | Live board | Shift briefing labelled "Written by an LLM (model) and checked against the board"; every %, time and P-code in it matches the board | Rerun 2026-12-12 (Cloud Run, gemini-3-flash-preview): label shown; West P2 92% 08:00 and Northeast P2 85% 19:00, P3/P4 lists all match the board; second board (Saved history): Bruce P1 98% 01:00, Northwest P1 98% 02:00 match | Passed | Screenshot, `tests/llm_eval_results.csv`; `tests/evidence/qa_ui_rerun_20261212.md` |
| QA-09 **LLM rejection** | REQ-5 | Run `python tests/test_briefing.py` | 21 labelled cases | All PASS; cases L07–L13 and L20 show "template" with the rejection reason (invented %, wrong time, wrong priority, missing P1, unknown zone, too long, empty) | Dry run 2026-11-29: 21/21 passed | Passed | Console output |
| QA-10 **Fallback** | REQ-6 | Start the app with no LLM settings; open Today's board | No LLM | Shift briefing labelled "Template briefing (LLM not used: no LLM configured)"; it lists the P1 and P2 zones with the same numbers as the board | Rerun 2026-12-12 (local, no LLM settings): label "Template briefing (LLM not used: no LLM configured)"; West P2 92% 08:00 and Northeast P2 85% 19:00 listed, same as the board | Passed | Screenshot; `tests/evidence/qa_ui_rerun_20261212.md` |
| QA-11 **Visualization** | REQ-7 | Look at the risk map; hover over the largest red circle | Board | Circle colours follow the legend bands (red ≥ 75%, orange 50–75%, yellow 25–50%, green < 25%); the tooltip shows zone, risk, priority, action and stress hours | Rerun 2026-12-12 (Cloud Run): all 10 tooltips show zone, risk, band, priority, action and stress hours, and every circle's colour matches its legend band, e.g. West 92% Very high (red) · P2 Prepare · 15.8 h; Toronto 29% Moderate (yellow) · P4 · 1.7 h; Niagara 33% Moderate (yellow) · P4 · 3.6 h; Bruce 18% Low (green) · P4 · 1.6 h | Passed | `tests/evidence/qa_ui_rerun_20261212.md`; `tests/evidence/qa11_tooltip_{toronto,niagara,bruce}_20261212.png` |
| QA-12 Narrative | REQ-7 | Sidebar → **2026 backtest** | — | Headline "meets 20 of 22 KPIs"; scorecard table with 22 rows (20 Met, 2 Near) | Dry run (local): shown as expected | Passed | Screenshot |
| QA-13 Export | REQ-1 | Today's board → **Download CSV** | Click | A CSV with 10 data rows, one per zone, with the same priorities as the table | — | Not yet run | |
| QA-14 API security (optional) | REQ-4 | `curl <API_URL>/score/ieso` with no header | No `X-API-Key` | HTTP 401 "Invalid or missing X-API-Key" | Dry run 2026-11-29: 401 returned; with the key, 200 and a scored board. Live 2026-12-12 (Cloud Run revision grid-stress-api-00003): LIVE-2 401 | Passed | Terminal log; `tests/evidence/live_smoke_20261212_0043.md` (cut-offs 45/75/92), `tests/evidence/live_smoke_20261212_0106.md` (30/70/92, revision grid-stress-api-00004) |
| QA-15 API what-if (optional) | REQ-3 | `curl -X POST <API_URL>/score -H "X-API-Key: <key>" -H "Content-Type: application/json" -d @tests/qa_inputs/api_what_if.json`, or run `python tests/smoke_live.py` | Toronto 12000 MW, 1 hour | HTTP 200; JSON board with all 10 zones, each with priority, peak risk and 24 hourly probabilities | Automated 2026-12-12: `test_api.py` passed locally; live on Cloud Run (revision grid-stress-api-00003) LIVE-3: HTTP 200, 10-zone board (Bruce P1, Northwest P1, Toronto P2 …) | Passed | pytest output; `tests/evidence/live_smoke_20261212_0043.md` (cut-offs 45/75/92), `tests/evidence/live_smoke_20261212_0106.md` (30/70/92, revision grid-stress-api-00004) |
| QA-16 **API invalid input** (optional) | REQ-4 | As QA-15 with `tests/qa_inputs/api_negative.json` | Toronto −5000 MW | HTTP 422 "Toronto: demand must be 0 MW or more"; no board | Automated 2026-12-12: passed locally (also 3×-record, unknown zone, text, hours 0 / 169 → 422); live on Cloud Run LIVE-4: HTTP 422 "Toronto: demand must be 0 MW or more" | Passed | pytest output; `tests/evidence/live_smoke_20261212_0043.md` (cut-offs 45/75/92), `tests/evidence/live_smoke_20261212_0106.md` (30/70/92, revision grid-stress-api-00004) |

## Known defects and limitations

| ID | Severity | Description | Status |
|---|---|---|---|
| D1 | Minor | The LLM validator can reject a correct briefing when a priority label comes before a list of zones (test L21). It fails safe: the template is shown | Accepted, documented |
| D2 | Minor | The validator does not catch unverifiable causes such as "due to cold weather" (test L06) | Accepted, documented |
| D3 | Minor | xgboost prints a warning at startup that the models were saved by an older version | Harmless with xgboost 3.2.0; fix by re-saving the models |
| D4 | — | IESO publishes daily with a lag, so the board describes the next 24 h from the last published hour, not from now | By design; current readings go through Score my demand |
| D5 | Major | `POST /score` with `"base": "ieso"` returned a bare HTTP 500 when the IESO download failed | Fixed 2026-12-12: now 502 "IESO refresh failed" (test `test_ieso_outage_score_with_ieso_base`) |
| D6 | Minor | The API input limits (0 MW to 3× record, hours 1–168) are new on branch `test-harness`; the Cloud Run API rejects them only after redeploying with `deploy.ps1`. The Streamlit upload has no MW limits | API part fixed: redeployed 2026-12-12 (grid-stress-api-00003), live check LIVE-4 passed. Streamlit limits: open, out of scope |
| D7 | Major | The deployed app used priority cut-offs 45/75/92, but every reported KPI was computed with 30/70/92 (ADR 0001) | Fixed 2026-12-12: `artifacts/meta.json` recalibrated to 30/70/92 from the saved models (no retraining) and redeployed as grid-stress-api-00004 / grid-stress-ui-00009; live check 6/6 passed. Observed results dated before 2026-12-12 were recorded with 45/75/92; QA-01, 03, 04, 08, 10 and 11 were rerun on 2026-12-12 with 30/70/92 |
