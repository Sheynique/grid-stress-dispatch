# Grid Stress & Maintenance Dispatch

Shared language for forecasting stress in Ontario's IESO transmission zones and planning maintenance crews a shift ahead.

## Language

### Forecast and priority

**Zone**:
One of the ten IESO transmission zones the **Board** ranks.
_Avoid_: Region, area, LDC

**Board**:
The ranking of all ten **Zones** by **Priority** for the next 24 hours, issued at one **Issue hour**.
_Avoid_: Dashboard, outlook, report

**Issue hour**:
The last hour of demand a **Board** is built from; its forecasts cover the 24 hours after it.
_Avoid_: Run time, current time

**Severity band**:
How high a **Zone**'s peak chance of stress is over the next 24 hours: Low, Moderate, High or Extreme.
_Avoid_: Risk level, severity tier

**Persistence band**:
How many stress hours a **Zone** is expected to have over the next 24 hours: Brief, Short, Sustained or Prolonged.
_Avoid_: Duration, length

**Priority**:
A **Zone**'s place on the **Board**, read from its **Severity band** and **Persistence band**: P1 Act now, P2 Prepare, P3 Monitor or P4 Routine.
_Avoid_: Rank, urgency, alert level

**Stress hour**:
An hour whose demand in a **Zone** is graded Warning or Critical against that **Zone**'s normal for the same month and hour in the previous year; Watch hours are not stress.
_Avoid_: Peak hour, overload, high-demand hour

**Stress onset**:
The first forecast hour on a **Board** expected to be a **Stress hour**.
_Avoid_: Peak (the peak is the most likely hour, not the first)

**Off-cycle alert**:
A **Zone** raised to **P1** or **P2** between two scheduled **Boards**, after hourly scoring confirms it for a set number of hours.
_Avoid_: Escalation (on its own), interim board

### Crew planning

**Late crew**:
A crew assigned to a **P1** or **P2** **Zone** that will arrive after its deadline, two hours before **Stress onset**; it still counts as an assigned crew and is always shown as late.
_Avoid_: Delayed crew, missed dispatch

**Crew escalation**:
The outcome for a **P1** zone when no own, transferred or mutual-aid crew can reach it, so the zone is handed to a contractor or regional coordination.
_Avoid_: Escalation (on its own), contractor call-out

### Shift briefing

**Shift briefing**:
A short plain-language summary of one **Board** for the crew supervisor, listing **P1** and **P2** **Zones** first.
_Avoid_: Summary, report, LLM answer

**LLM briefing**:
A **Shift briefing** written by the LLM and accepted because every percentage, time, **Priority** and **Zone** in it matches the **Board**.
_Avoid_: AI briefing, generated briefing

**Template briefing**:
A **Shift briefing** filled in from the **Board** by fixed wording, shown whenever no LLM is set up or an **LLM briefing** is rejected.
_Avoid_: Fallback text, default briefing
