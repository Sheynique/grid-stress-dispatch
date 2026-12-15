# Final deliverables – what is left and how to submit it

The four final documents are drafts with **[TO FILL: …]** and **[TO CONFIRM: …]** markers. Fill them in, change anything that is wrong, and push under your own Git name: the contract grades each person's contribution from the commit history (§10.2).

| File | Contract §9 item | Who finishes it |
|---|---|---|
| `docs/CHARTER.md` | Final project charter | Both: names, Gate 1 date and decision, missing scope changes |
| `docs/EXECUTIVE_REPORT.md` | Executive report | Both: names, QA counts after the dry run |
| `docs/PRESENTATION.md` | Final presentation | Teammate: who presents what, QA counts, demo driver |
| `docs/CONTRIBUTIONS.md` | Contribution record | Each member: own rows and own reflection |

## Checklist

- [ ] Run QA-02, 05, 06, 07 and 13 (steps in `docs/QA_PLAN.md`), record the results and screenshots in `tests/evidence/`
- [ ] Update the QA counts in `EXECUTIVE_REPORT.md` and `PRESENTATION.md` (slide 9)
- [ ] Fill in every `[TO FILL` and check every `[TO CONFIRM` (search for them: `git grep -n "TO FILL\|TO CONFIRM" docs`)
- [ ] Each member writes their own reflection in `CONTRIBUTIONS.md`, without AI
- [ ] Both members prepare with `docs/PRESENTATION_PREP.md`: demo runbook and question bank
- [ ] Record the presentation together (plan in `docs/PRESENTATION_PREP.md`), then **each member uploads the same video** to the assignment on the course page
- [ ] Keep the IESO notice on every slide or page that shows IESO data

## How to edit and push

```
git pull
git switch final-deliverables
# edit the files
git add docs tests/evidence
git commit -m "Fill in <file>: <what you changed>"
git push
```

Then open a pull request from `final-deliverables` into `main` on GitHub, or add your commits to the open one.
