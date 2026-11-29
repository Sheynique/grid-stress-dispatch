# Data card – IESO hourly zonal demand

| Field | Value |
|---|---|
| **Source** | Independent Electricity System Operator (IESO), public report *PUB_DemandZonal* |
| **Access** | `https://reports-public.ieso.ca/public/DemandZonal/PUB_DemandZonal_{YEAR}.csv`, one CSV per year, downloaded fresh on every run. No account needed |
| **Licence / permission** | Published openly by IESO on its public reports site. **Team to confirm and cite** the IESO website terms of use (ieso.ca → Terms of Use) before submission |
| **Unit of analysis** | One zone-hour: hourly demand (MW) for one of 10 IESO transmission zones |
| **Zones** | Northwest, Northeast, Ottawa, East, Toronto, Essa, Bruce, Southwest, Niagara, West |
| **Period** | 1 Jan 2022 00:00 – 15 Nov 2026 23:00 in the report; the app downloads up to the latest published day |
| **Size** | 42,719 raw hourly rows → 42,720 after re-indexing; 427,200 zone-hours |
| **Personal / sensitive data** | None. These are aggregate system demand figures with no individuals, customers or locations finer than a zone |
| **Publication lag** | IESO publishes once a day (about 08:00), up to the previous day. The app cannot see the current hour unless the user enters readings |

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
