# Executive report – Grid Stress & Maintenance Dispatch Assistant

Draft of 12 Dec 2026 · Sheynique Sam, **[TO FILL: teammate's full name]**. Replace every **[TO FILL: …]** and check every **[TO CONFIRM: …]** before submission (contract §9, "Executive report").

## Summary

A dispatch supervisor using this assistant at each shift handover would have been warned of 88.4% of 2026's zone stress events, a median of 21 hours ahead, with 89.2% of "act now" (P1) alerts proving correct. We recommend a supervised pilot: the board ranks zones and plans crews, and the supervisor keeps every dispatch decision.

**The problem.** Supervisors at Ontario's local distribution companies plan crews from yesterday's demand and experience. Unusual demand in a transmission zone ("stress") is hard to see a shift ahead. Missing it leaves a zone without a crew when equipment is most loaded; over-reacting wastes crew hours.

**The question we answered.** Which of the 10 IESO transmission zones need a crew, a standby call or monitoring in the next 24 hours?

## What we built

The Grid Stress & Maintenance Dispatch Assistant is a web app that turns IESO's public hourly demand into a ranked crew plan, with no code editing needed to use it.

1. **Data:** it downloads IESO's hourly demand for 10 zones and cleans it (99.998% complete).
2. **Forecast:** for each zone and each of the next 24 hours, two machine-learning models (XGBoost and CatBoost) estimate the chance of a stress hour, judged against that zone's own pattern for the same month and hour.
3. **Priority:** how high the peak risk is and how many stress hours are expected place each zone in P1 (act now), P2 (prepare), P3 (monitor) or P4 (routine).
4. **Crew plan:** written rules assign a crew to every P1 zone, pre-position it before the peak, or escalate when no crew is free.
5. **Shift briefing:** an LLM (Google Gemini) writes a short handover note from the board. A checker compares every number, time, zone and priority with the board; if anything differs, a plain template note is shown instead.

The supervisor sees a headline, P1–P4 counts, a risk map, the crew table and the briefing. A **Score my demand** view lets them enter current readings, because IESO publishes once a day for the previous day.

## Evidence

All results come from the 2026 test year (1 Jan – 15 Nov 2026, 318 days), which was kept apart and never used to tune the models. The operating setup meets 20 of the 22 targets the team set.

| Measure | Target | Result |
|---|---|---|
| Stress events warned (P1 + P2) | ≥ 70% | **88.4%** |
| P1 alerts that were correct | ≥ 60% | **89.2%** |
| Median warning time | ≥ 4 h | **21 h** |
| Escalations per day | ≤ 3 | **2.9** |
| Balance of catches and false alarms, 6 h ahead (F1) | ≥ 0.50 | 0.463, near miss |
| Crews sent where stress happened | ≥ 70% | 69.1%, near miss |

**Compared with the simple rule.** The baseline a supervisor already uses is persistence: "what is stressed now will be stressed then". The models add most in the planning window, 3 to 12 hours ahead, where persistence breaks down; at 1 hour and 24 hours ahead persistence is about as good, because stress repeats on the daily cycle.

F1 by hours ahead (higher is better; persistence at 1, 3 and 24 h read off the report chart):

| Hours ahead | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| XGBoost + CatBoost | 0.80 | 0.62 | 0.53 | **0.47** | 0.51 |
| Persistence | 0.79 | 0.54 | 0.34 | **0.24** | 0.51 |

The same numbers are drawn as a chart on the "Baseline vs model" slide of the presentation.

**The LLM briefing.** In 15 real Gemini drafts, none contained an invented number, time, zone or priority; 14 passed the checker and 1 was rejected by an overly strict rule, so the template was shown. 21 labelled test cases cover normal, ambiguous, invalid and outage inputs.

**Acceptance tests.** **[TO CONFIRM after the QA dry run: 11 of 16 QA cases have passed, 3 passed with a limitation (checked by automated tests, not yet in the app's screens) and 2 are still to run (refresh and CSV download).]** 45 automated tests pass, and the deployed app passed a 6-step live check on 12 Dec 2026.

## Limitations

The results support ranking zones for attention, not claims about equipment.

- **Demand only.** There are no asset ratings or weather inputs, so "stress" means unusual demand for the zone, not equipment overload.
- **Zones are coarse.** Real stress happens at feeders and stations, not across a whole zone.
- **Uneven zones.** Northwest 12 hours ahead is the weakest case (F1 0.263); West is also below average.
- **Assumed crews.** The 13 crews, hub cities and travel times are placeholders, not utility data.
- **Daily data lag.** IESO publishes once a day for the previous day; current readings must be entered by hand.
- **Clustered events.** About 79% of stress events follow stress in the previous 24 hours, so part of the long warning time comes from multi-day episodes.
- **LLM wording.** The checker catches wrong facts but not an added cause such as "due to cold weather"; 15 real drafts is a small sample.

## Recommendation

Run a supervised pilot for one season: the supervisor uses the board at each handover and keeps every dispatch decision, while the team records where they agreed or overrode it.

1. **Pilot with a human in charge.** Use the board to rank zones and plan crews; never connect it to dispatch systems.
2. **Replace the assumed crew data** with the utility's real crew counts, hub locations and travel times before trusting the crew plan.
3. **Add weather and asset data** to separate weather-driven stress from structural growth, starting with Ottawa and Northwest.
4. **Re-learn the thresholds every January** from the previous year, as the 2025 demand step-up showed they drift.
5. **Measure the pilot** on the same targets: events warned, P1 correctness and escalations per day.

The evidence supports a pilot, not unsupervised use: results come from one test year, and two of 22 targets are near misses.

## Data source and AI disclosure

Demand data: IESO public report PUB_DemandZonal, used under the IESO website Terms of Use. IESO does not endorse this project.

> Copyright © 2004-2026 Independent Electricity System Operator, all rights reserved. This information is subject to the Terms of Use set out in the IESO's website (www.ieso.ca)

AI disclosure (contract §12.6): this report was drafted with Claude (Anthropic) from the project's model card, LLM task card and QA plan, and reviewed by the team. The app's shift briefing is written by Google Gemini and checked against the board. Details: github.com/Sheynique/grid-stress-dispatch.
