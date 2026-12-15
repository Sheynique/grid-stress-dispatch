# QA rerun after the 30/70/92 cut-off switch – 2026-12-12

Team dry run (not the professor's acceptance run). Cloud app: `https://grid-stress-ui-dfrravehba-pd.a.run.app`, revision grid-stress-ui-00009 (cut-offs 30/70/92). Local app for QA-10: `streamlit run service.py` with no LLM settings, same commit. Observations were read from the page text and its "JSON response" section in a browser.

## Today's board (cloud) – QA-01, QA-03, QA-08, QA-11

- Caption: "IESO zonal demand available up to Thu 10 Dec 2026, 23:00."
- Headline: "No zone needs a crew now; West and Northeast should prepare for an inspection"
- Tiles: P1 0 · P2 2 (West, Northeast) · P3 4 (Northwest, Essa, East, Ottawa) · P4 4 (Niagara, Southwest, Toronto, Bruce) → 10

| Zone | Priority | Peak risk | Severity × Persistence | Predicted peak | Crew |
|---|---|---|---|---|---|
| West | P2 | 0.915 | High × Sustained | 2026-12-11 08:00 | Own LDC crew (pre-position) |
| Northeast | P2 | 0.851 | High × Sustained | 2026-12-11 19:00 | Own LDC crew (pre-position) |
| Northwest | P3 | 0.804 | Moderate × Sustained | 2026-12-11 02:00 | No crew needed |
| Essa | P3 | 0.791 | Moderate × Short | 2026-12-11 17:00 | No crew needed |
| East | P3 | 0.716 | Moderate × Sustained | 2026-12-11 17:00 | No crew needed |
| Ottawa | P3 | 0.686 | Moderate × Short | 2026-12-11 17:00 | No crew needed |
| Niagara | P4 | 0.331 | Low × Short | 2026-12-11 15:00 | No crew needed |
| Southwest | P4 | 0.329 | Low × Short | 2026-12-11 17:00 | No crew needed |
| Toronto | P4 | 0.291 | Low × Brief | 2026-12-11 16:00 | No crew needed |
| Bruce | P4 | 0.177 | Low × Brief | 2026-12-11 12:00 | No crew needed |

- **QA-03:** priority matrix shows West and Northeast in High × Sustained (P2); every zone sits in the cell of its own priority.
- **QA-08:** label "Written by an LLM (gemini-3-flash-preview) and checked against the board". Text: West (P2) 92% at 08:00; Northeast (P2) 85% at 19:00; P3 Northwest, Essa, East, Ottawa; P4 Niagara, Southwest, Toronto, Bruce. All match the table above.
- **QA-11:** legend Very high ≥ 75% / High 50–75% / Moderate 25–50% / Low < 25%. Tooltips read on hover:
  - West 92% (Very high) · P2 Prepare · 15.8 h
  - Northeast 85% (Very high) · P2 Prepare · 14.7 h
  - Northwest 80% (Very high) · P3 Monitor · 13.4 h
  - Essa 79% (Very high) · P3 Monitor · 6.4 h
  - East 72% (High) · P3 Monitor · 12.9 h
  - Ottawa 69% (High) · P3 Monitor · 6 h
  - Southwest 33% (Moderate) · P4 Routine · 3.2 h
  - Toronto 29% (Moderate, yellow) · P4 Routine · 1.7 h
  - Niagara 33% (Moderate, yellow) · P4 Routine · 3.6 h
  - Bruce 18% (Low, green) · P4 Routine · 1.6 h
  - These three were hovered by the team in a full-size browser (screenshots cropped to the map: `qa11_tooltip_toronto_20261212.png`, `qa11_tooltip_niagara_20261212.png`, `qa11_tooltip_bruce_20261212.png`). All 10 zones checked. The IESO notice strip under each screenshot was added afterwards, below the captured area.

## Score my demand → Saved history, values unchanged (cloud) – QA-04

Board issued 2026-11-18 00:00: P1 2 (Bruce, Northwest) · P2 0 · P3 4 · P4 4.

| Zone | Priority | Stress now | Crew mode | Crew status |
|---|---|---|---|---|
| Bruce | P1 | yes | Immediate response | Respond now – Own LDC crew |
| Northwest | P1 | yes | Immediate response | Respond now – Own LDC crew |
| other 8 zones | P3 / P4 | no | – | No crew needed |

LLM briefing for this board: "Bruce is P1 with a peak risk of 98% at 01:00 …; Northwest is P1 with a peak risk of 98% at 02:00 …" (board: 0.981 at 01:00, 0.977 at 02:00).

## Local app, no LLM – QA-10

Same Today's board as the cloud app (identical tiles and zones). Briefing label: "Template briefing (LLM not used: no LLM configured)". Text: "West – P2 Prepare: peak risk 92% at 08:00, about 15.8 h of stress expected; crew: Own LDC crew." / "Northeast – P2 Prepare: peak risk 85% at 19:00, about 14.7 h …" / P3 and P4 lists as on the board.

---

Copyright © 2004-2026 Independent Electricity System Operator, all rights reserved. This information is subject to the Terms of Use set out in the IESO's website (www.ieso.ca)
