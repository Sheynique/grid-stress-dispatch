# Final presentation – Grid Stress & Maintenance Dispatch Assistant

Slide text and speaker notes for the final presentation: 10 slides plus a technical appendix (contract §9 recommends at most 10). Draft of 12 Dec 2026.

The designed deck is a Claude artifact owned by Sheynique; it exports to PowerPoint or PDF. Edit the text here, then either update the deck or build the slides from this file. Replace every **[TO FILL: …]**. Slides 3, 5, 6, 7 and 10 show IESO data, so each keeps the IESO notice in its footer.

IESO notice (footer): *Copyright © 2004-2026 Independent Electricity System Operator, all rights reserved. This information is subject to the Terms of Use set out in the IESO's website (www.ieso.ca)*

---

## 1. Cover

**Which zones need a crew in the next 24 hours?**

Grid Stress & Maintenance Dispatch Assistant: Ontario's public demand data turned into a ranked crew plan for the shift supervisor.

Sheynique Sam · **[TO FILL: teammate's name]** · December 2026

> Notes: Open with the question a dispatch supervisor faces at every shift handover. Introduce both team members and who presents which part. About 30 seconds. **[TO FILL: who presents which slides]**

## 2. Problem and stakeholder

**Supervisors plan crews from yesterday's demand, so stress in a zone is hard to see a shift ahead**

| Who | The decision | Cost of a bad call |
|---|---|---|
| The dispatch and maintenance supervisor at a local distribution company, at shift handover: 00:00, 06:00, 12:00 and 18:00 | Which of Ontario's 10 transmission zones get a crew, a standby call or monitoring in the next 24 hours | A missed event leaves a zone without a crew when equipment is most loaded. Too many false alarms waste crew hours and trust |

"Stress" here means unusual demand for that zone, compared with its own pattern for the same month and hour. It is not a claim about equipment condition.

> Notes: Keep this short. Missing an event is costlier than a standby call, which is why the models favour recall (F2) later on.

## 3. Data

**One public source: IESO hourly demand for 10 zones, 99.998% complete after cleaning**

- 427k zone-hours, Jan 2022 – Nov 2026
- 10 IESO transmission zones, from Northwest to Niagara
- 0.19% short meter spikes removed (Hampel filter)
- 0 personal or sensitive records: aggregate demand only

| Split, strictly by time | Period | Use |
|---|---|---|
| Train | 2022–2024 | Fit the models |
| Validate | 2025 | Early stopping, alert thresholds, priority cut-offs |
| Test | 1 Jan – 15 Nov 2026 (318 days) | All reported results; never used for tuning |

Footer: Data: IESO public report PUB_DemandZonal + IESO notice.

> Notes: Mention the limits now so they are not a surprise later: demand only, no weather or asset data, and the 2025 level shift in East, Northeast and Essa that led to sliding thresholds.

## 4. Method

**Five steps turn demand into a crew plan; only the last one uses an LLM**

1. **Label – Stress hours:** Warning or Critical against the zone's month-hour baseline from the previous year
2. **Forecast – ML ensemble:** XGBoost + CatBoost per zone and hour ahead (T+1 to T+24); thresholds tuned for F2
3. **Rank – P1–P4 priority:** peak risk × expected stress hours, cut at the 30/70/92nd percentiles of 2025
4. **Plan – Crew rules:** every P1 zone gets a crew, is pre-positioned before its peak, or is escalated
5. **Explain – LLM briefing:** Gemini writes the handover note; a checker or the template keeps it true

Steps 1–4 are deterministic and reproducible. The LLM never computes risk, priority or crew assignments.

> Notes: Why F2: F-beta with beta 2 treats recall as twice as important as precision. Tuning for F2 raised recall 6 hours ahead from 0.626 to 0.757, at the cost of precision. Why 30/70/92: ADR 0001, the cut-offs behind every reported KPI.

## 5. Baseline vs model

**The models beat persistence most 3 to 12 hours ahead: F1 0.47 vs 0.24 at 12 hours**

Line chart, F1 by hours ahead, planning window (3–12 h) shaded:

| Hours ahead | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| XGBoost + CatBoost | 0.80 | 0.62 | 0.53 | 0.47 | 0.51 |
| Persistence (stress now = stress later) | 0.79 | 0.54 | 0.34 | 0.24 | 0.51 |

Footer: F1 on the 2026 test year. Persistence at 1, 3 and 24 h read off the report chart + IESO notice.

> Notes: Say what did not improve: at 1 hour and 24 hours ahead persistence is about as good, because stress repeats on the daily cycle. The gain is in the planning window, which is where a supervisor needs it. PR-AUC lift over random is 6 to 11 times.

## 6. Results on the 2026 test year

**The operating setup meets 20 of 22 targets; the two misses are close**

- **88.4%** of stress events warned as P1 or P2 (target ≥ 70%)
- **89.2%** of P1 "act now" alerts were correct (target ≥ 60%)
- **21 h** median warning before an event (target ≥ 4 h)
- **2.9** escalations a day (target ≤ 3)

| Near miss | Target | Result | Why |
|---|---|---|---|
| F1, 6 hours ahead | ≥ 0.50 | 0.463, near | Thresholds favour recall over precision (F2) |
| Dispatch hit rate | ≥ 70% | 69.1%, near | Escalations send more crews |

Footer: Operating setup: 4 boards a day plus confirmed P1/P2 escalations + IESO notice.

> Notes: Be honest about the misses: they come from a deliberate choice to catch more events. Part of the long warning time comes from multi-day episodes: about 79% of events follow stress in the previous 24 hours.

## 7. Live demo (3 minutes)

**From today's board to a crew decision, without editing code**

1. Today's board: headline, P1–P4 counts, risk map
2. Hover a zone: risk, priority, action, stress hours
3. Shift briefing: LLM-written and checked
4. Score my demand: Toronto at 12,000 MW, risk rises
5. 2026 backtest: the KPI scorecard

**If the internet fails:** run it locally with `streamlit run service.py` and use **Score my demand → Saved history**. With no LLM, the template briefing appears and says so.

Footer: App: grid-stress-ui-dfrravehba-pd.a.run.app + IESO notice.

> Notes: Rehearse this once, timed. Today's board may have no P1 zone; to show a P1 crew assignment, use Score my demand → Saved history and score unchanged values (board issued 18 Nov 2026: Bruce and Northwest are P1, "Respond now – Own LDC crew"). **[TO FILL: who drives the demo]**

## 8. The LLM component

**The LLM writes the handover note, and a checker makes sure every fact comes from the board**

- **Why an LLM, not only a template:** it chooses what to stress, such as a P1 zone already in stress versus one peaking later, and joins related zones in plain language. The numbers stay deterministic.
- **How it is kept honest:** any percentage, time, zone or priority that differs from the board, a missing P1/P2 zone, or a reply over 170 words: the template briefing is shown instead, and the page says which one is used.
- **0** invented facts in 15 real Gemini drafts · **14/15** drafts accepted (1 over-strict reject) · **21** labelled test cases · **1** known gap: an added cause, such as "cold weather"

Footer: Gemini gemini-3-flash-preview on Vertex AI. Details: LLM_TASK_CARD.md

> Notes: Show a rejected draft and its reasons if time allows. The LLM never computes risk, priority or crews; its output is a draft for the supervisor, and the board is the source of truth.

## 9. Quality assurance

**[TO FILL after the QA dry run: 11 of 16] acceptance tests pass in the app, and 45 automated tests pass in the repository**

| Status | Cases | What they cover |
|---|---|---|
| Passed | **[TO FILL: 11]** | Main flow, ML output, P1 crews, LLM briefing and rejection, template fallback, map, scorecard, API key and limits |
| Passed with limitation | **[TO FILL: 3]** | What-if, invalid file, offline: passed in automated tests, still to run in the app's screens |
| Not yet run | **[TO FILL: 2]** | Refresh button and CSV download |

- **Found and fixed:** deployed priority cut-offs did not match the reported KPIs (D7); IESO outages gave a bare 500 (D5)
- **Found and fixed:** a dropped IESO connection quietly showed last year's data (D8); downloads now retry or fail clearly
- **Accepted:** the checker can reject a correct briefing (D1) and misses added causes (D2); both fail safe or are disclosed

Footer: QA plan and evidence: docs/QA_PLAN.md and tests/evidence/

> Notes: Update these counts after QA-02, 05, 06, 07 and 13 are run. The professor runs the QA plan as the acceptance user.

## 10. Limits and recommendation

**Recommendation: a one-season pilot where the supervisor keeps every dispatch decision**

**What limits the evidence:** demand only, no asset or weather data, so stress is not equipment overload. Zones are coarse. Crew counts and travel times are assumed. Results come from one test year, and Northwest 12 hours ahead is weak (F1 0.263).

**Next steps**
1. Pilot with a human in charge; no link to dispatch systems
2. Replace assumed crews with the utility's real data
3. Add weather and asset data, starting with Ottawa and Northwest
4. Re-learn thresholds every January

Footer: IESO does not endorse this project + IESO notice. AI disclosure: slides drafted with Claude (Anthropic) and reviewed by the team.

> Notes: End on the recommendation and invite questions. Be ready to explain F2, the 30/70/92 cut-offs (ADR 0001), late crews and escalations in your own words for the individual defense.

---

## Appendix A. Priority matrix

**Priority comes from peak risk and how long the stress lasts**

| Severity ↓ / Persistence → | Brief | Short | Sustained | Prolonged |
|---|---|---|---|---|
| **Extreme** | P3 | P2 | **P1** | **P1** |
| **High** | P3 | P2 | P2 | **P1** |
| **Moderate** | P4 | P3 | P3 | P2 |
| **Low** | P4 | P4 | P3 | P3 |

Severity = peak stress probability in the next 24 h. Persistence = expected stress hours. Both are cut at the 30th, 70th and 92nd percentiles of 2025, separately for each issue hour (ADR 0001). P1 Act now · P2 Prepare · P3 Monitor · P4 Routine.

Source: `mvp_pipeline.py` (PRIORITY), `docs/adr/0001-priority-cut-offs.md`

> Notes: For the defense: 30/70/92 replaced 45/75/92 on 12 Dec 2026 because the deployed app did not match the cut-offs the KPIs were computed with. On 2026 with four boards a day, event recall rose from 79.9% to 84.8% with P1 precision unchanged at 91.1%.
