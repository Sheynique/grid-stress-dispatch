# Contribution record – Grid Stress & Maintenance Dispatch Assistant

Draft of 12 Dec 2026. Each member edits their own row, then commits under their own Git name (contract §9 "Contribution record", §10.2 "Verifiable contribution").

## Team and roles

The repository at github.com/Sheynique/grid-stress-dispatch is the verifiable record.

| Member | Role | Main responsibilities |
|---|---|---|
| Sheynique Sam | Technical lead, repository owner | Data pipeline, ML models, priority and crew rules, app and API, LLM briefing, deployment, technical documents, test harness |
| Victor Okwueze | QA and presentation lead | QA dry run of the open cases (QA-02, 05, 06, 07, 13) and the final presentation and demo script, as assigned in the 29 Nov 2026 handoff note. **[TO FILL: anything else you did]** |

## Generative AI use

Generative AI helped write code, documents and tests; every decision it touched was made or approved by the team, and every result was checked by running the tests or the app (contract §12.6).

| Tool | What it helped with | What the team decided or checked |
|---|---|---|
| Claude (Anthropic) in Claude Code | Dashboard redesign, risk map, LLM briefing and validator, deployment fixes, draft technical documents | Reviewed the code and ran the app before each commit |
| Claude (Anthropic) in Claude Code | Test harness, API input limits, glossary, ADR 0001, cut-off recalibration script, licence list, D8 fix, IESO notice, QA rerun evidence | Chose the glossary terms, the 30/70/92 cut-offs, the API limits and the late-crew rule; 45 tests and a 6-step live check pass |
| Claude (Anthropic) | Drafts of the final charter, executive report, presentation and this record | Team to review every figure against the repository and edit before submitting |
| Google Gemini (in the app) | Writes the shift briefing at run time | A deterministic validator checks every figure; the template is shown on any mismatch |
| **[TO FILL: any other AI tool a member used]** | | |
