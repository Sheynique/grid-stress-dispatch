# QA plan – acceptance tests (contract §13.1)

**Precondition for all tests:** app installed and started as in `README.md` (`streamlit run service.py`) and opened at http://localhost:8501, unless the test says otherwise. Internet access is needed for the IESO download.
**Test data:** live IESO PUB_DemandZonal, the saved history in `artifacts/`, and the files in `tests/qa_inputs/` (team to add).

## Requirements under test

_Team: align these IDs with the approved charter._

| ID | Requirement |
|---|---|
| REQ-1 | Produce a P1–P4 board for all 10 zones from the latest public IESO data, without editing code |
| REQ-2 | Every P1 zone gets a crew assignment or an explicit escalation |
| REQ-3 | Users can score their own demand values (what-if) |
| REQ-4 | Invalid input and data outages are handled without crashing |
| REQ-5 | The LLM briefing only states facts that are on the board; anything else is rejected |
| REQ-6 | The app works with no LLM (template fallback), and the page shows which one is used |
| REQ-7 | Results are communicated visually (map, charts, KPI scorecard) |

## Test cases

Status: Passed · Failed · Blocked · Passed with limitation · **Not yet run**.
Observed results marked "dry run 2026-11-29" were recorded during development, not by the professor.

| ID | Req | Steps | Input | Expected result | Observed result | Status | Evidence |
|---|---|---|---|---|---|---|---|
| QA-01 **Main flow** | REQ-1 | Start the app; wait for **Today's board** | None | Caption "IESO zonal demand available up to …"; headline sentence; four P1–P4 tiles whose counts add up to 10 | Dry run 2026-11-29 (local, pinned install): data to Sat 28 Nov 2026 23:00; "Bruce needs a crew now; Northeast should prepare"; tiles 1/1/3/5 | Passed | Screenshot |
| QA-02 Refresh | REQ-1 | Click **Pull latest IESO data** | Click | Spinner "Downloading IESO zonal demand…", then the board reloads with the same or newer "available up to" time | — | Not yet run | |
| QA-03 **ML output** | REQ-1 | In the crew table, read Severity and Persistence for the top zone; find that cell in the priority matrix | Top row | The zone's Priority equals the matrix cell's P-code, and the zone name appears in that cell | Dry run: Bruce, Extreme × Sustained → P1 cell, shows "Bruce" | Passed | Screenshot |
| QA-04 **Stakeholder key requirement** | REQ-2 | Look at the crew column for every P1 zone | Board | Each P1 zone shows a crew ("Own LDC crew", "Internal transfer", "Mutual aid…") or "ESCALATE – contractor / regional coordination"; never "No crew needed" | Dry run: Bruce P1 → "Respond now – Own LDC crew" | Passed | Screenshot |
| QA-05 What-if scoring | REQ-3 | Sidebar → **Score my demand** → Saved history → set Toronto **Your MW** to 12000 → **Score** | Toronto = 12000 MW, 1 hour | Board appears below; Toronto's Peak risk is higher than in a run with the unchanged value | — | Not yet run | |
| QA-06 **Invalid input** | REQ-4 | Score my demand → **Upload CSV / JSON** → upload a file with text in the MW columns | `tests/qa_inputs/bad.csv` (e.g. `Datetime,Toronto` / `abc,xyz`) | Red message "Couldn't read the file (…)"; the page keeps working; typed values still score | — | Not yet run | |
| QA-07 **Error condition** | REQ-4 | Disconnect from the internet; restart the app; open Today's board; then Score my demand → Saved history → Score | Network off | Today's board: "Couldn't download IESO data (…)". Score my demand with Saved history still returns a board | — | Not yet run | |
| QA-08 **LLM output** | REQ-5 | Configure an LLM (README, optional section); open Today's board | Live board | Shift briefing labelled "Written by an LLM (model) and checked against the board"; every %, time and P-code in it matches the board | Dry run on the Cloud Run deployment (Vertex, gemini-3-flash-preview): label shown; Bruce P1 98% 00:00, Northeast P2 90% 19:00 match the board | Passed | Screenshot, `tests/llm_eval_results.csv` |
| QA-09 **LLM rejection** | REQ-5 | Run `python tests/test_briefing.py` | 21 labelled cases | All PASS; cases L07–L13 and L20 show "template" with the rejection reason (invented %, wrong time, wrong priority, missing P1, unknown zone, too long, empty) | Dry run 2026-11-29: 21/21 passed | Passed | Console output |
| QA-10 **Fallback** | REQ-6 | Start the app with no LLM settings; open Today's board | No LLM | Shift briefing labelled "Template briefing (LLM not used: no LLM configured)"; it lists the P1 and P2 zones with the same numbers as the board | Dry run (local): label shown; Bruce P1 98% 00:00 and Northeast P2 90% 19:00 listed | Passed | Screenshot |
| QA-11 **Visualization** | REQ-7 | Look at the risk map; hover over the largest red circle | Board | Circle colours follow the legend bands (red ≥ 75%, orange 50–75%, yellow 25–50%, green < 25%); the tooltip shows zone, risk, priority, action and stress hours | Dry run (Cloud Run): Bruce, Northeast, Northwest red; East, West, Ottawa orange; Essa yellow; Toronto, Southwest, Niagara green | Passed (tooltip not yet checked) | Screenshot |
| QA-12 Narrative | REQ-7 | Sidebar → **2026 backtest** | — | Headline "meets 20 of 22 KPIs"; scorecard table with 22 rows (20 Met, 2 Near) | Dry run (local): shown as expected | Passed | Screenshot |
| QA-13 Export | REQ-1 | Today's board → **Download CSV** | Click | A CSV with 10 data rows, one per zone, with the same priorities as the table | — | Not yet run | |
| QA-14 API security (optional) | REQ-4 | `curl <API_URL>/score/ieso` with no header | No `X-API-Key` | HTTP 401 "Invalid or missing X-API-Key" | Dry run 2026-11-29: 401 returned; with the key, 200 and a scored board | Passed | Terminal log |

## Known defects and limitations

| ID | Severity | Description | Status |
|---|---|---|---|
| D1 | Minor | The LLM validator can reject a correct briefing when a priority label comes before a list of zones (test L21). It fails safe: the template is shown | Accepted, documented |
| D2 | Minor | The validator does not catch unverifiable causes such as "due to cold weather" (test L06) | Accepted, documented |
| D3 | Minor | xgboost prints a warning at startup that the models were saved by an older version | Harmless with xgboost 3.2.0; fix by re-saving the models |
| D4 | — | IESO publishes daily with a lag, so the board describes the next 24 h from the last published hour, not from now | By design; current readings go through Score my demand |
