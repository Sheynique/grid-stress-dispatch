# Final deliverables – what is left and how to submit it

The four final documents are drafts with **[TO FILL: …]** and **[TO CONFIRM: …]** markers. Fill them in, change anything that is wrong, and push under your own Git name: the contract grades each person's contribution from the commit history (§10.2).

| File | Contract §9 item | Who finishes it |
|---|---|---|
| `docs/CHARTER.md` | Final project charter | Both: names, Gate 1 date and decision, missing scope changes |
| `docs/EXECUTIVE_REPORT.md` | Executive report | Both: names, QA counts after the dry run |
| Final presentation (PowerPoint and recorded video, kept outside the repository) | Final presentation | Both: who presents what; each member uploads the video |
| `docs/CONTRIBUTIONS.md` | Contribution record | Each member: own row in Team and roles |

## Checklist

- [x] Run QA-02, 05, 06, 07 and 13 (done 15 Dec 2026; evidence in `tests/evidence/`)
- [x] Update the QA counts in `EXECUTIVE_REPORT.md` and the presentation (all 16 pass, 15 Dec 2026)
- [ ] Fill in every `[TO FILL` and check every `[TO CONFIRM` (search for them: `git grep -n "TO FILL\|TO CONFIRM" docs`)
- [ ] Both members prepare with the presentation prep guide (demo runbook and question bank, shared outside GitHub)
- [ ] Record the presentation together (plan in the prep guide), then **each member uploads the same video** to the assignment on the course page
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
