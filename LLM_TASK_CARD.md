# LLM task card – Shift briefing

| Field | Content |
|---|---|
| **Task** | Turn the scored P1–P4 board into a 3–6 line shift-handover briefing, ordered by urgency. |
| **User** | Dispatch / maintenance supervisor at shift handover (00/06/12/18). |
| **Why an LLM, not a template** | The template lists every P1/P2 zone the same way. The LLM decides what to stress (e.g. a P1 zone already in stress vs one peaking later) and joins related zones in plain language. The numbers themselves stay deterministic. |
| **Permitted input** | Only the scored board from the ML core (`ScoringService.to_json`). There is no free-text user input, so there is no prompt-injection path. |
| **Supplied context** | A facts JSON per zone: priority, action, peak risk %, peak time, expected stress hours, stress-now flag, crew status/mode, inspection. Built in `briefing.facts_from_result`. |
| **Instruction** | `briefing.SYSTEM`: use only the given facts, copy numbers exactly, P1 then P2 then a P3/P4 summary, no causes, no new actions, plain text, under 150 words. |
| **Model / provider** | Deployed: **Gemini `gemini-3-flash-preview` on Vertex AI** (`LLM_PROVIDER=vertex`), called with the Cloud Run service account through Application Default Credentials. The organisation's policy blocks API keys, so no key exists. Temperature 0.1, thinking level low. Zero-cost alternatives in the same code: **Ollama** (local, offline, Route A) and the Gemini API free tier (key-based, unavailable under this org policy). Vertex AI is billed per token, about 1–2k tokens per briefing (fractions of a cent), and briefings are cached for 1 h. |
| **Expected output** | Plain-text bullet lines, each P1/P2 zone with its priority, risk, peak time and crew action. |
| **Validation (deterministic)** | `briefing.validate` rejects the text when: any % is not a board risk · a time doesn't match the peak time of the zone named on that line · a zone is labelled with the wrong P-code · a P1/P2 zone is missing · an unknown zone is labelled with a P-code · it is empty or over 170 words. |
| **Fallback** | `briefing.template_briefing` builds the briefing from the same facts. It is used when no LLM is configured, the call fails or times out (40 s), or the validator rejects the text. The app labels which one is shown, and the rejected draft plus reasons are viewable. |
| **Rejection criteria (refuse, no LLM call)** | A board with an unknown or duplicate zone, an invalid priority, a risk outside 0–1, or no zones (`BoardError`). |
| **Limits** | The LLM never computes risk, priority or crew assignments (the ML core and routing rules do). Its output is a draft for human review; the board is the source of truth. |
| **Known risks** | Hallucinated numbers, times or zones (caught by the validator) · Unverifiable wording such as "likely due to cold weather" is **not** caught (case L06) · Fluent but misleading emphasis · Free-tier quota or outage (falls back to the template). |

## Labelled test set (`tests/test_briefing.py`)

18 team-labelled cases, run with a stub LLM so the results are reproducible: `python tests/test_briefing.py`.

| ID | Category | Case | Expected | Result |
|---|---|---|---|---|
| L01 | representative | Accurate briefing, normal day | LLM text shown | PASS |
| L02 | representative | Short accurate briefing | LLM text shown | PASS |
| L03 | representative | Quiet day, no P1/P2 | LLM text shown | PASS |
| L04 | representative | Heavy day, four P1 zones | LLM text shown | PASS |
| L05 | ambiguous | Markdown bold, "98 %" spacing | Cleaned, shown | PASS |
| L06 | ambiguous | Adds an unverifiable cause ("cold weather") | Shown – **known limitation** | PASS |
| L19 | ambiguous | Grouped "P3 or P4" label (real Gemini output) | LLM text shown | PASS |
| L20 | reject | Grouped label that excludes the real priority | Template | PASS |
| L21 | ambiguous | Correct text, label before zones (real Gemini output) | Template – **known false reject** | PASS |
| L07 | reject | Invented percentage (95% vs 98%) | Template | PASS |
| L08 | reject | Real time attached to the wrong zone | Template | PASS |
| L09 | reject | Wrong priority (Northeast P1 vs P2) | Template | PASS |
| L10 | reject | P1 zone left out | Template | PASS |
| L11 | reject | Invented zone ("Sudbury – P1") | Template | PASS |
| L12 | reject | Over 170 words | Template | PASS |
| L13 | reject | Empty reply | Template | PASS |
| L14 | fallback | LLM unreachable | Template | PASS |
| L15 | fallback | LLM timeout | Template | PASS |
| L16 | refuse | Board with unknown zone | Refused, no LLM call | PASS |
| L17 | refuse | Risk 1.4 (outside 0–1) | Refused, no LLM call | PASS |
| L18 | refuse | Empty board | Refused, no LLM call | PASS |

Found during testing:
- L08 first **failed** because the validator only checked that a time existed somewhere on the board. It now checks the time against the zone named on the same line.
- The first real Gemini reply was accurate but **rejected**: "…Southwest, and Niagara are P3 or P4" matched only "P3". Grouped labels are now allowed when the zone's real priority is in the group (L19), and a grouped label that excludes it is still rejected (L20).
- L21 is left as a documented **false reject**: when the label comes before a list of zones, the validator can attach the next label to the wrong zone. This fails safe, because the template is shown.

## Real-LLM evaluation

`python tests/llm_eval.py 5` runs the normal, quiet and heavy boards 5 times each against the configured LLM and saves `tests/llm_eval_results.csv` with the acceptance rate and every rejected draft. Record the results here once an LLM is connected:

| Date | Provider / model | Runs | Accepted by validator | Main rejection reasons |
|---|---|---|---|---|
| 2026-11-29 | Vertex AI / gemini-3-flash-preview (global) | 15 (5 × normal, quiet, heavy) | **14 / 15 (93%)** | 1 false reject on the quiet board (label-before-zone phrasing, see L21); no invented numbers, times, zones or priorities were found in any of the 15 drafts |

Interpretation: on these boards, every draft that reached the validator was factually consistent with the board. The one rejection was the validator being stricter than needed, which costs only LLM wording (the template is shown), never accuracy. 15 runs is a small sample, so this is evidence of feasibility, not a reliability guarantee.
