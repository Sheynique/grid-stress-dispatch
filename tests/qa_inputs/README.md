# QA input files

Files the professor uses in the QA plan (`docs/QA_PLAN.md`). Checked automatically by `tests/test_qa_inputs.py`.

| File | Used in | What it is |
|---|---|---|
| `bad.csv` | QA-06 | Text where a date and a MW value should be: the app must show "Couldn't read the file" and keep working |
| `good_rows.csv` | QA-05, QA-06 | Two valid hourly rows (Toronto 12000 MW, Ottawa ~1100 MW) |
| `good_one_hour.json` | QA-05 | One new hour, Toronto 12000 MW, placed right after the last real hour |
| `api_what_if.json` | QA-15 | API body: Toronto 12000 MW for 1 hour → HTTP 200 and a board |
| `api_negative.json` | QA-16 | API body: Toronto −5000 MW → HTTP 422 "demand must be 0 MW or more" |
