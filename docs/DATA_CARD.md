# Data card – IESO hourly zonal demand

| Field | Value |
|---|---|
| **Source** | Independent Electricity System Operator (IESO), public report *PUB_DemandZonal* |
| **Access** | `https://reports-public.ieso.ca/public/DemandZonal/PUB_DemandZonal_{YEAR}.csv`, one CSV per year, downloaded fresh on every run. No account needed |
| **Licence / permission** | IESO website [Terms of Use](https://www.ieso.ca/Terms-of-Use) (last updated 25 Jul 2022, checked 12 Dec 2026): a limited, non-exclusive licence to use and reproduce IESO content, provided the IESO copyright notice is included on every reproduction. See "Licence and attribution" below |
| **Unit of analysis** | One zone-hour: hourly demand (MW) for one of 10 IESO transmission zones |
| **Zones** | Northwest, Northeast, Ottawa, East, Toronto, Essa, Bruce, Southwest, Niagara, West |
| **Period** | 1 Jan 2022 00:00 – 15 Nov 2026 23:00 in the report; the app downloads up to the latest published day |
| **Size** | 42,719 raw hourly rows → 42,720 after re-indexing; 427,200 zone-hours |
| **Personal / sensitive data** | None. These are aggregate system demand figures with no individuals, customers or locations finer than a zone |
| **Publication lag** | IESO publishes once a day (about 08:00), up to the previous day. The app cannot see the current hour unless the user enters readings |

## Licence and attribution

The zonal demand files are IESO content under the IESO website Terms of Use (last updated 25 July 2022; checked by the team on 12 December 2026). The terms grant a limited, non-exclusive, non-sublicensable, non-transferable licence to use and reproduce the content, on condition that every reproduction carries this notice:

> Copyright © 2004-2026 Independent Electricity System Operator, all rights reserved. This information is subject to the Terms of Use set out in the IESO's website (www.ieso.ca)

| Where the project reproduces IESO data | Notice |
|---|---|
| `artifacts/demand_clean.pkl` in the repository (cleaned copy of the CSVs) | In this data card and in `README.md` |
| The app's board, charts, map and CSV / JSON downloads (derived from the data) | Shown in the app: under the download buttons and as a footer on every view (since grid-stress-ui-00010, 12 Dec 2026). Not added to the machine-readable `?format=json` output or the REST API |
| Screenshots in `tests/evidence/` and the QA rerun notes | Notice added under each image and at the end of the notes (12 Dec 2026) |
| Report and presentation | **Team to add** the notice, e.g. in the report's data section and on the slide footer or a sources slide |

How the project meets the acceptable-use terms:

- **No individuals.** The data are aggregate zone demand; the project does not try to identify anyone (terms forbid identifying individuals).
- **No overloading.** The app downloads at most one CSV per year of data per refresh, not repeated scraping.
- **No IESO trade-marks.** The app and documents do not use IESO logos or imply IESO endorsement; IESO is named only as the data source.
- **As-is data.** IESO gives no warranty on availability, accuracy or currency, which is one reason the board is decision support for a human supervisor, not an automatic dispatch.

## Data dictionary

| Column | Type | Unit | Meaning |
|---|---|---|---|
| `Datetime` | timestamp (hourly) | Eastern time, hour-ending converted to hour start | Index of each row |
| `Northwest` … `West` (10 columns) | float | MW | Average demand in the zone for that hour |

Derived inside the pipeline (not stored as data): 19 hourly features per zone (calendar and cyclic terms; 24 h and 168 h rolling mean and SD; 1 h ramp, absolute ramp, previous-day peak-to-average ratio), 7 statistical-layer features and 6 target-hour features. See the report, "Feature engineering".

## Quality and cleaning

| Check | Found | Action |
|---|---|---|
| Fully duplicated rows | 0 | Drop exact duplicates |
| Duplicate timestamps | 0 | Keep first row per hour |
| Missing hours | 1 (1 May 2025 00:00) | Re-index to a full hourly range |
| Zero / negative demand | 1 (Bruce) | Treated as missing |
| Missing after re-indexing | 11 | Time-interpolated, gaps ≤ 6 h |
| Short meter spikes | 804 hours (0.19% of zone-hours) | Hampel filter: 24 h window, 5 σ, runs ≤ 6 h only |

Completeness after cleaning is 99.998%. Example spike: Bruce read 734 MW on 19 May 2023 against a mean of about 107 MW.

## Coverage and splits

| Split | Period | Use |
|---|---|---|
| Train | 2022–2024 (2023–2024 for the sliding-threshold models) | Fit models |
| Validate | 2025 | Early stopping, decision thresholds, priority cut-offs |
| Test | 1 Jan – 15 Nov 2026 (318 days) | All reported results; never used for tuning |

The split is strictly by time, with a purge gap of h hours for a T+h model.

## Limitations

- **Demand only.** There are no asset ratings, ages or equipment limits, so "stress" means unusual demand for the zone, not equipment overload.
- **No weather.** Weather-driven stress (Ottawa is the clearest case) can't be separated from structural growth.
- **Coarse zones.** Real stress happens at feeders and stations, not across a whole zone.
- **Level shift.** Demand stepped up in 2025 in East, Northeast and Essa, which drove the switch to sliding thresholds.
- **Assumed operations data.** Crew counts (13), hub cities, travel times and the zone-to-LDC mapping are placeholders, not IESO data.

## Risks

See `RISK_REGISTER.md`. The data carries no privacy risk; the main risk is over-interpreting zone-level demand as asset condition.
