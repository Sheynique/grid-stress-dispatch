# Final presentation – preparation guide for both team members

**Change from the professor:** the final presentation is now a **detailed recorded presentation**, not in person. Both members appear in the same recording, and **each member submits the same video separately** through the assignment on the Capstone course page.

With no live Q&A, the video itself has to answer the technical questions and show the live tests. The recording plan below does that; the question bank still prepares each of us for the individual defense.

Slide text and speaker notes: `docs/PRESENTATION.md`. Requirements: `docs/CHARTER.md` (REQ-1 to REQ-7). Acceptance tests: `docs/QA_PLAN.md`.

## Recording plan

**Before recording**

- [ ] Check the assignment page for a length limit, file type and size limit; adjust the timings below to fit
- [ ] QA-02, 05, 06, 07 and 13 run, and slide 9 shows the final QA counts
- [ ] Tool: Windows 11 Snipping Tool (Win + Shift + R, with microphone on) for screen and voice; OBS Studio (free) or a Teams/Zoom meeting recording to show both faces. Whoever is not sharing joins the call so both voices are on one recording
- [ ] Do Not Disturb on, email and chat closed, browser zoom 125%, a quiet room and a headset microphone
- [ ] Open both cloud links 10 minutes before (Cloud Run sleeps when idle) and start the local app
- [ ] Load the API key with the command under "REST API", which does not print it. Never scroll the terminal back over it
- [ ] Record a 30-second test and play it back for sound and readability

**Running order** (both members present and demonstrate; target about 20–25 minutes)

| Part | Who | Content | Covers |
|---|---|---|---|
| 1. Introduction (1 min) | Both | Each says their name and role, on camera | All members present |
| 2. Problem and solution (3 min) | **[TO FILL]** | Slides 1–3: stakeholder, decision, harm, data | Business problem and solution |
| 3. Architecture and decisions (4 min) | **[TO FILL]** | Slide 4 and `docs/ARCHITECTURE.md` diagram; "Architecture in two minutes" below; why XGBoost + CatBoost, F2, 30/70/92, a validated LLM, Cloud Run | Architecture, technologies, decisions |
| 4. Live demo (8 min) | Both, split the steps | Demo runbook steps 1–13, saying the requirement for each ("this shows REQ-3") | All functions; requirements met |
| 5. Live tests (3 min) | **[TO FILL]** | `python -m pytest -q` (45 passed), `python tests/smoke_live.py` (6/6), REST calls (401, 200, 422), Wi-Fi off → IESO error, Saved history still works | Live application tests |
| 6. Results and QA (3 min) | **[TO FILL]** | Slides 5, 6, 8, 9: baseline vs model, 20 of 22 KPIs, LLM evaluation, QA status, defects found and fixed | Requirements met, reliability |
| 7. Technical Q&A (3 min) | Both, alternating | Each answers 3 questions from the bank on camera, e.g. 9, 11, 17, 21, 27, 29 | Technical questions |
| 8. Limits and recommendation (1 min) | **[TO FILL]** | Slide 10; say the known gaps (D2, D6) openly | Honesty about scope |

**After recording**

- [ ] Watch it all once: no API key, email, notification or personal information on screen; every part audible
- [ ] Trim the start and end only; no cuts inside the demo, so it is clearly live
- [ ] Name it `GridStress_FinalPresentation_<team>.mp4` and share the same file with each other
- [ ] **Each member uploads the same file** to the assignment on the course page, and checks it plays after upload
- [ ] Keep a copy in OneDrive or Google Drive and put the link in `tests/evidence/README.md` (GitHub refuses files over 100 MB)

## Before recording (setup checklist)

**The day before recording**

- [ ] Both laptops: `git pull`, `.venv\Scripts\activate`, `pip install -r requirements.txt`, `python -m pytest -q` (all tests pass), `streamlit run service.py` opens at http://localhost:8501
- [ ] Run the five open QA cases (QA-02, 05, 06, 07, 13) and update the QA counts on slide 9
- [ ] One full timed rehearsal, including the offline backup and the API calls
- [ ] Each of us answers the question bank below aloud, without notes

**30 minutes before recording**

- [ ] Open the cloud app https://grid-stress-ui-dfrravehba-pd.a.run.app and wait for Today's board. Cloud Run sleeps when idle: the first load can take 15–30 s
- [ ] Wake the API: open https://grid-stress-api-dfrravehba-pd.a.run.app/health (should show `{"status":"ok"...}`)
- [ ] Start the local app in a second window as a backup (`streamlit run service.py`)
- [ ] Load the API key into a terminal **without showing it** (see "REST API" below). Never put the key on screen, in slides or in screenshots (contract §12.2)
- [ ] Have `tests/qa_inputs/` open in File Explorer for the upload tests

**Expected, not errors:** an xgboost warning about an older model version at startup (D3); the local app showing "Template briefing (LLM not used: no LLM configured)" (that is the fallback, REQ-6).

## Demo runbook: every function, mapped to the requirements

| # | Requirement | Do this | Say this | Expected |
|---|---|---|---|---|
| 1 | REQ-1 | Open **Today's board** | "The latest IESO data, scored for all 10 zones, with no code editing" | Caption "IESO zonal demand available up to …", headline, P1–P4 tiles adding up to 10 |
| 2 | REQ-1 | Click **Pull latest IESO data** | "IESO publishes once a day; this downloads it again" | Spinner, board reloads with the same or newer date |
| 3 | REQ-7 | Hover circles on the **risk map** | "Colour = risk band; the tooltip gives the action" | Zone, peak risk, band, priority, action, expected stress hours |
| 4 | REQ-1 | Point at the **priority matrix** | "Severity × persistence decides P1–P4; cut-offs 30/70/92 (ADR 0001)" | Each zone sits in the cell of its priority |
| 5 | REQ-2 | Sidebar → **Score my demand** → Saved history → **Score** (values unchanged) | "Today has no P1, so here is a board that does" | Bruce and Northwest P1, "Respond now – Own LDC crew" |
| 6 | REQ-3 | Same page: Toronto **Your MW** = 12000 → **Score** | "What-if: the supervisor enters current readings" | Toronto's peak risk rises |
| 7 | REQ-4 | **Upload CSV / JSON** → `tests/qa_inputs/bad.csv` | "Bad input is refused with a reason" | Red "Couldn't read the file (…)"; the page keeps working |
| 8 | REQ-3 | Upload `tests/qa_inputs/good_rows.csv` → **Score** | "Several hours at once from a file" | Board scored from the file |
| 9 | REQ-5 | Read the **shift briefing** on the cloud app | "Gemini writes it; a checker compares every number, time, zone and priority with the board" | Label "Written by an LLM (gemini-3-flash-preview) and checked against the board" |
| 10 | REQ-5 | If shown, open **Why the LLM's draft was rejected** | "Any mismatch: the template is shown, and you can see why" | Rejected draft and reasons |
| 11 | REQ-6 | Switch to the **local** app | "No LLM configured: the app still works" | "Template briefing (LLM not used: no LLM configured)" |
| 12 | REQ-1 | **Download CSV** and **Download JSON** | "Results can be exported" | CSV with 10 rows, one per zone |
| 13 | REQ-7 | Sidebar → **2026 backtest** | "20 of 22 targets met on a test year never used for tuning" | Headline and 22-row KPI scorecard |
| 14 | REQ-4 | REST API calls (below) | "The same core as an API, with a key and input limits" | 401 without key, 200 with key, 422 for bad values |
| 15 | REQ-4 | Only if asked: Wi-Fi off, restart local app | "IESO down: a clear error, saved history still works" | "Couldn't download IESO data (…)"; Score my demand → Saved history works |

### REST API (PowerShell)

Load the key without printing it (it lives only in the Cloud Run setting and changes on every full deploy):

```powershell
$env:API_KEY = (gcloud run services describe grid-stress-api --project capstone-1-516213 --region northamerica-northeast2 --format json | ConvertFrom-Json).spec.template.spec.containers[0].env | Where-Object name -eq API_KEY | ForEach-Object value
```
```powershell
$api = "https://grid-stress-api-dfrravehba-pd.a.run.app"
```

| Test | Command | Expected |
|---|---|---|
| Health | `Invoke-RestMethod "$api/health"` | status ok |
| No key | `Invoke-WebRequest "$api/score/ieso" -SkipHttpErrorCheck \| Select StatusCode` | 401 |
| What-if | `Invoke-RestMethod "$api/score" -Method Post -Headers @{"X-API-Key"=$env:API_KEY} -ContentType application/json -Body '{"values":{"Toronto":12000}}'` | Full board |
| Negative MW | same, body `'{"values":{"Toronto":-5}}'` with `-SkipHttpErrorCheck` on `Invoke-WebRequest` | 422 with a reason |
| Unknown zone | body `'{"values":{"Sudbury":5000}}'` | 422 |

Shortcut for all of these at once: `python tests/smoke_live.py` (with `API_URL` and `API_KEY` set) runs six checks and saves evidence.

### Known gaps to say openly in the recording

- **Upload in the app has no MW limits (D6).** The API refuses negative or impossible values, but a CSV with, say, −500 MW uploaded in the app is scored. Say so; do not pretend otherwise.
- **The checker misses added causes (D2)**, e.g. "due to cold weather"; it can also reject a correct briefing (D1), which fails safe.
- **Today's board may have no P1.** Use step 5 to show crew assignment.

## Architecture in two minutes

- **One codebase, two entry points:** `service.py` (Streamlit app) and `api.py` (FastAPI). Both call `scoring_service.py`, so the app and the API give the same board.
- **Deterministic core:** `mvp_pipeline.py` (download, cleaning, 19 features, stress labels, models, priority matrix) → `dispatch.py` (crew rules). Same input, same board.
- **One non-deterministic step:** `briefing.py`. The LLM gets only facts from the board, its draft is validated, and the template is the fallback. The LLM never computes risk, priority or crews.
- **Data paths:** live IESO download (retried 3 times, D8), saved cleaned history in `artifacts/` when IESO fails, and user readings appended after the last real hour.
- **Deployment:** the same container image runs as two Cloud Run services, `grid-stress-ui` and `grid-stress-api`, chosen by the `SERVICE` setting. The UI calls Gemini on Vertex AI with the service account (no API key in the code or repo). The local run is free and needs no account.
- **Diagram:** `docs/ARCHITECTURE.md`.

## Question bank

Answer each in your own words. Where to check is in brackets.

**Problem and data**

1. *Why this problem, and who is the user?* A dispatch supervisor at an LDC deciding crews at shift handover; a missed event costs more than a standby call. (CHARTER)
2. *Where does the data come from, and can you use it?* IESO PUB_DemandZonal, public hourly CSV per year; IESO Terms of Use, with their copyright notice on every reproduction. (DATA_CARD)
3. *How did you clean it?* Dropped duplicates, re-indexed to a full hourly range, zero or negative treated as missing, time-interpolated gaps ≤ 6 h, Hampel filter for short spikes (24 h window, 5 σ, runs ≤ 6 h): 804 hours, 0.19%. (DATA_CARD)
4. *What does "stress" mean?* An hour graded Warning or Critical against the zone's own month-hour baseline from the previous year: above P95, |z| ≥ 3 or outside the 3 × IQR fence; Critical above P99, a record, or z and IQR together. Unusual demand, not equipment overload. (MODEL_CARD)
5. *Why sliding thresholds?* Demand stepped up in 2025 in East, Northeast and Essa; fixed 2022–2024 thresholds flagged up to 27.7% of 2026 hours as stress. Sliding brought it to 6–10%. (MODEL_CARD)

**Models and evaluation**

6. *Why XGBoost + CatBoost?* Tabular data, non-linear effects, fast; the average of the two was more stable than either. Depth 4, 600 trees, class-weighted, early-stopped on 2025. (MODEL_CARD)
7. *Why one model per zone and horizon?* Direct multi-horizon: each hour ahead has its own model, so errors do not compound as in a recursive forecast.
8. *What is the baseline, and why that one?* Persistence ("stress now = stress later"): what a supervisor already does. Random gives the lift. (MODEL_CARD)
9. *Why PR-AUC and F1, not accuracy?* Stress is rare (about 8% of hours), so accuracy rewards always saying "no stress". PR-AUC and F1 measure how well the rare class is found.
10. *What is F2, and why tune for it?* F_β = (1+β²)PR / (β²P + R); β = 2 weights recall twice. Raised recall 6 h ahead from 0.626 to 0.757 at the cost of precision (0.499 → 0.348). (MODEL_CARD)
11. *How do you avoid leakage?* Only past data in features; splits strictly by time; a purge gap of h hours for a T+h model; 2026 never used for tuning.
12. *Where does the model not beat the baseline?* 1 h and 24 h ahead, because stress repeats on the daily cycle. The gain is 3–12 h ahead. (slide 5)
13. *What are the weakest cases?* Northwest 12 h ahead (F1 0.263) and West. Toronto 6 h ahead: 364 caught, 117 missed, 139 false alarms.
14. *Is the 21 h median warning real?* Partly inflated: about 79% of events follow stress in the previous 24 h, so multi-day episodes lengthen it.
15. *Which two KPIs are missed, and why?* F1 6 h ahead 0.463 (target 0.50), because thresholds favour recall; dispatch hit rate 69.1% (target 70%), because escalations send more crews.

**Priority and crews**

16. *How is priority decided?* Severity (peak probability in the next 24 h) × persistence (expected stress hours), each cut at the 30th, 70th and 92nd percentiles of 2025 per issue hour, then the matrix. (appendix slide, ADR 0001)
17. *Why 30/70/92 and not 45/75/92?* 30/70/92 came from the final FX2 search and is what every reported KPI used; the deployed app had 45/75/92 until 12 Dec, a mismatch we found and fixed (D7). Recalibrated from the saved models, no retraining. (ADR 0001)
18. *How are crews assigned?* 13 assumed crews at hub cities. A P1 zone already in stress: respond now with the nearest free crew. Peaking later: pre-position 2 h before onset. Arrives too late: marked "(LATE)". No crew: P1 escalates to contractor or regional coordination; P2 is deferred. Mutual aid only for P1. (`dispatch.py`, GLOSSARY)
19. *Are the crew numbers real?* No: placeholders, labelled as assumed in the app and the data card.

**LLM**

20. *Why an LLM instead of a template?* It chooses what to stress and joins related zones in plain language; numbers stay deterministic. (LLM_TASK_CARD)
21. *How do you stop it inventing facts?* Validator rejects any % not on the board, a time not matching that zone's peak, a wrong P-code, a missing P1/P2 zone, an unknown zone, empty or over 170 words. Then the template is shown.
22. *How was it evaluated?* 21 team-labelled cases with a stub LLM (representative, ambiguous, reject, fallback, refuse), plus 15 real Gemini runs: 14 accepted, 0 invented facts.
23. *What can still go wrong?* An added cause ("due to cold weather") is not detected (L06); a correct briefing can be rejected (L21), which fails safe.
24. *What if Gemini is down or there is no account?* Error, timeout (40 s) or no configuration → template briefing, labelled on the page. Ollama is the free local option.
25. *What does it cost?* Vertex AI per token, about 1–2k tokens per briefing (fractions of a cent), cached 1 h. The local run is free.

**Application and engineering**

26. *How do I run it?* `pip install -r requirements.txt`, `streamlit run service.py`, open http://localhost:8501; Ctrl+C to stop. (README)
27. *How is the API secured?* An `X-API-Key` header; the key is generated at deploy, stored only in the Cloud Run setting, never in the repo. Inputs limited to 0 MW – 3× the zone's record, hours 1–168; IESO failure returns 502.
28. *How do you know it works?* 45 automated tests, a 6-step live check of the deployed API, and the QA plan of 16 acceptance cases.
29. *What happens if IESO is unavailable?* Each yearly file is tried 3 times; then an error, and Score my demand → Saved history still works (D8 fix).
30. *Why are versions pinned?* xgboost must stay at 3.2.0 to load the saved models (seen breaking with 3.4.1). All licences are permissive. (THIRD_PARTY_LICENSES.md)
31. *Where did you use generative AI?* Disclosed in README and CONTRIBUTIONS: Claude for code, tests and draft documents; every decision reviewed and every result checked by running tests or the app.

**Responsible use**

32. *Could this cause harm?* Over-trusting it: it only recommends, a supervisor decides, and it never connects to dispatch systems. No personal data. (RISK_REGISTER)
33. *What would you do next?* A supervised one-season pilot, real crew data, weather and asset data, yearly threshold re-learning.
