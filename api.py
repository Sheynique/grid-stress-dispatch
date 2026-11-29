"""REST API around the capstone ScoringService (FastAPI).

GET  /health
GET  /score/ieso            latest IESO zonal demand -> P1-P4 board + crew plan
POST /score                 your own demand
       {"values": {"Toronto": 7041, "Ottawa": 1001}, "hours": 1}          (MW per zone, held N hours)
   or  {"rows": [{"Datetime": "2026-11-28 17:00", "Toronto": 7041, ...}]}  (hourly rows)
Set API_KEY env var to require an X-API-Key header.
"""
import os
from typing import Dict, List, Optional

import pandas as pd
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel

from scoring_service import ZONES, ScoringService

ART = os.environ.get("ARTIFACTS", "artifacts")
API_KEY = os.environ.get("API_KEY")
app = FastAPI(title="Grid Stress Scoring API")
_svc: Optional[ScoringService] = None


def svc() -> ScoringService:
    global _svc
    if _svc is None:
        _svc = ScoringService(ART)
    return _svc


def auth(x_api_key: str = Header(default=None)):
    if API_KEY and x_api_key != API_KEY:
        raise HTTPException(401, "Invalid or missing X-API-Key")


class ScoreRequest(BaseModel):
    values: Optional[Dict[str, float]] = None
    hours: int = 1
    rows: Optional[List[dict]] = None
    base: str = "saved"  # "saved" or "ieso"


def _run(base, new, source):
    s = svc()
    demand = s.add_hours(base, new) if new is not None and len(new) else base
    board, plan, probs = s.score(demand)
    return s.to_json(board, plan, probs, source)


@app.get("/health")
def health():
    svc()
    return {"status": "ok", "zones": ZONES}


@app.get("/score/ieso", dependencies=[Depends(auth)])
def score_ieso():
    try:
        return _run(svc().history("ieso"), None, "IESO PUB_DemandZonal")
    except Exception as e:
        raise HTTPException(502, f"IESO refresh failed: {e}")


@app.post("/score", dependencies=[Depends(auth)])
def score(req: ScoreRequest):
    s = svc()
    try:
        base = s.history("ieso" if req.base == "ieso" else "saved")
        if req.rows:
            df = pd.DataFrame(req.rows)
            if "Datetime" in df:
                df = df.set_index(pd.to_datetime(df.pop("Datetime")))
            new = df
        elif req.values:
            bad = [z for z in req.values if z not in ZONES]
            if bad:
                raise ValueError(f"Unknown zones {bad}; valid: {ZONES}")
            new = s.hours_from_values(base, req.values, req.hours)
        else:
            raise ValueError("Provide 'values' or 'rows'")
        return _run(base, new, "your demand (API)")
    except ValueError as e:
        raise HTTPException(422, str(e))
