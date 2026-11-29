# As-built architecture

Grid Stress & Maintenance Dispatch Assistant, as implemented on 2026-11-29.
Solid boxes are deterministic. The dashed box is the only non-deterministic (LLM) step.

```mermaid
flowchart TD
    U([Dispatch supervisor<br/>web browser]) -->|opens page / clicks<br/>Pull latest IESO data| UI

    subgraph APP[Streamlit app · service.py]
        UI[Minimum interface<br/>Today's board · Score my demand · 2026 backtest]
    end

    subgraph DATA[Data]
        IESO[(IESO PUB_DemandZonal<br/>public hourly CSV, one per year)]
        SAVED[(artifacts/demand_clean.pkl<br/>saved cleaned history)]
        USER[/Your MW per zone<br/>typed or CSV/JSON upload/]
    end

    subgraph CORE[Analytical / ML core · deterministic]
        CLEAN[Clean + 19 features<br/>Hampel spikes, rolling stats, ramps]
        STAT[Statistical layer<br/>month-hour baseline → stress label]
        ML[XGBoost + CatBoost ensemble<br/>per zone × horizon T+1…T+24<br/>sliding thresholds, F2 alert cut-offs]
        MATRIX[Priority matrix v3<br/>severity × persistence → P1–P4]
        ROUTE[Crew routing rules<br/>two-mode protocol, 13 assumed crews]
        BASE[Baselines: persistence, random<br/>offline evaluation only]
    end

    subgraph LLMBOX[LLM shift briefing · briefing.py]
        FACTS[Facts from board<br/>refuse bad boards: BoardError]
        LLM{{Gemini 3 Flash on Vertex AI<br/>via service account ADC<br/>or Ollama, or none}}
        VAL[Validator<br/>%, times, P-codes, coverage,<br/>unknown zones, length]
        TPL[Template briefing<br/>deterministic fallback]
    end

    IESO -->|download on refresh| CLEAN
    SAVED -->|fallback if IESO fails| CLEAN
    USER -->|appended after last real hour| CLEAN
    CLEAN --> STAT --> ML --> MATRIX --> ROUTE
    BASE -. compared in report / backtest page .- ML
    ROUTE --> BOARD[Board + crew plan + 24 h probabilities]
    BOARD --> FACTS --> LLM -->|draft text| VAL
    VAL -->|accepted| OUT
    VAL -->|rejected| TPL
    LLM -.->|error / timeout / not configured| TPL
    TPL --> OUT
    BOARD --> OUT[Page output<br/>briefing · risk map · bar chart · matrix ·<br/>24 h outlook · crew table · CSV/JSON download]
    OUT --> U

    style LLM stroke-dasharray: 5 5
```

## Components and responsibility

| Component | File | Deterministic? | Failure point and handling |
|---|---|---|---|
| Interface | `service.py` | Yes | — |
| IESO download | `mvp_pipeline.fetch_recent_ieso` | Yes | IESO unreachable → error message; **Score my demand → Saved history** still works |
| Scoring core | `scoring_service.py`, `mvp_pipeline.py` | Yes (fixed models) | Missing models → startup error |
| Crew routing | `dispatch.py` | Yes (written rules) | No free crew → "ESCALATE" or "Deferred" status |
| LLM briefing | `briefing.py` | **No** | Any LLM error, timeout or failed check → template briefing, labelled on the page |
| REST API (optional) | `api.py` | Yes | Requires `X-API-Key`; not needed for the demo |

## What the LLM may and may not do

- **May:** reword and prioritise the board's facts for a supervisor.
- **May not:** compute risk, priority or crew assignments; add numbers, times, zones or causes; act on anything. Its output is a draft; the board stays the source of truth.

## Deployment

- **Main (graded) path:** local `streamlit run service.py` (see README). It is free, and the LLM is optional.
- **Optional public demo:** Google Cloud Run, two services built from one Dockerfile (`grid-stress-ui`, `grid-stress-api`), region northamerica-northeast2.

## Changes since the Gate 2 architecture

_Team to fill in: compare with the approved Gate 2 diagram. Since the last version the team shared, the following were added:_

| Change | Why |
|---|---|
| Report-style dashboard (insight titles, KPI scorecard, backtest page) | Communicate findings, not only charts (contract §4 "Visualization and narrative") |
| Risk map of zones at hub cities | Stakeholder asked for a geographic view |
| LLM shift briefing with validator + template fallback | Mandatory LLM component (contract §4.2) |
| Vertex AI through ADC instead of an API key | The organisation's policy blocks API keys |
| Cloud Run public deployment | Optional sharing with the group; local run remains the main path |

## Excluded (out of scope)

- Real-time SCADA or meter feeds; asset ratings and equipment limits; weather inputs.
- Automatic dispatch or any action in external systems (the app only recommends).
- User accounts or sign-in on the dashboard.
