# QA UI run of the remaining cases – 15 Dec 2026

QA-02, 05, 06, 07 and 13 run in the app's own screens (local app, `LLM_PROVIDER=none`, http://localhost:8501), driven by a scripted Edge browser (puppeteer-core). Screenshots are full browser windows at 1440 × 900.

| Case | What was done | Observed | Status | Evidence |
|---|---|---|---|---|
| QA-02 Refresh | Today's board → **Pull latest IESO data** | Before and after: "available up to Mon 14 Dec 2026, 23:00" (IESO had not yet published 15 Dec). The app log shows a fresh download right after the click (`loaded 2025`, `loaded 2026` at 16:22). The spinner was too brief to capture | Passed | `qa02_after_refresh_20261215.png` |
| QA-13 Export | Today's board → **Download CSV** | `grid_stress_2026-12-14_2300.csv`: 10 rows, one per zone; priorities match the tiles (P2 West, East, Northeast; P3 Essa, Northwest, Ottawa, Southwest, Niagara; P4 Toronto, Bruce) | Passed | `qa13_download_20261215.csv`, `qa13_board_table_20261215.png` |
| QA-06 Invalid input | Score my demand → **Upload CSV / JSON** → `tests/qa_inputs/bad.csv` | Red message "Couldn't read the file (Unknown datetime string format, unable to parse: abc)."; the page kept working; typed values then scored a full board | Passed | `qa06_bad_file_20261215.png`, `qa06_page_still_scores_20261215.png` |
| QA-05 What-if | Score my demand → Saved history → **Score** unchanged, then Toronto **Your MW** 5371 → 12000 → **Score** | Toronto peak risk 32% (P4) unchanged → **100% (P1)** at 12000 MW | Passed | `qa05_toronto_12000_entered_20261215.png`, `qa05_whatif_board_20261215.png` |
| QA-07 Error condition | A second copy of the app on port 8502 with its internet blocked (HTTP/HTTPS proxy set to a closed local port); Today's board, then Score my demand → Saved history → **Score** | Today's board: "Couldn't download IESO data (IESO 2025 file failed after 3 tries: … No connection could be made …). Try Pull latest IESO data again in a minute, or use Score my demand → Saved history." Saved history: full board issued 2026-11-18 00:00 | Passed | `qa07_offline_board_error_20261215.png`, `qa07_offline_saved_history_board_20261215.png` |

Notes

- QA-07 blocked the network for the app process only, not with Wi-Fi off, so the session running the test stayed online. The app saw the same failure as with no internet. Repeat it with Wi-Fi off in the recording if you want to show it live.
- While setting up QA-05, a mis-typed edit left Toronto at **0 MW**; the app accepted it and scored Toronto at 92%. A sudden drop is also unusual demand, so this is consistent with the stress definition, but it shows that typed values below a realistic minimum are not refused in the app (see D6).

Copyright © 2004-2026 Independent Electricity System Operator, all rights reserved. This information is subject to the Terms of Use set out in the IESO's website (www.ieso.ca)
