"""
REST API tests (api.py), run in-process with FastAPI's TestClient: no server, no cloud, no secrets.

Covers QA-14 (API key), REQ-3 (score your own demand), REQ-4 (invalid input and IESO outage).
Run:  python -m pytest tests/test_api.py -v
"""
import urllib.error

import pandas as pd
import pytest
from fastapi.testclient import TestClient

import api
import mvp_pipeline as mp

PRIORITIES = {"P1", "P2", "P3", "P4"}


@pytest.fixture(scope="module")
def client(service):
    return TestClient(api.app)


@pytest.fixture(autouse=True)
def no_key(monkeypatch):
    """Tests run without an API key unless a test sets one."""
    monkeypatch.setattr(api, "API_KEY", None)


@pytest.fixture(scope="module")
def scored(client):
    """One real what-if request, shared by the response-shape tests (scoring takes ~6 s)."""
    r = client.post("/score", json={"values": {"Toronto": 7041}, "hours": 1})
    assert r.status_code == 200, r.text
    return r.json()


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "zones": mp.ZONES}


# ── QA-14: API key ──────────────────────────────────────────────────────────────
@pytest.mark.parametrize("headers", [{}, {"X-API-Key": "wrong"}], ids=["missing", "wrong"])
def test_key_required_when_set(client, monkeypatch, headers):
    monkeypatch.setattr(api, "API_KEY", "test-key")
    r = client.post("/score", json={"values": {"Toronto": 7041}}, headers=headers)
    assert r.status_code == 401
    assert r.json()["detail"] == "Invalid or missing X-API-Key"


def test_key_accepted(client, monkeypatch):
    # an invalid body that is rejected only after the key check: proves the key passed without scoring
    monkeypatch.setattr(api, "API_KEY", "test-key")
    r = client.post("/score", json={}, headers={"X-API-Key": "test-key"})
    assert r.status_code == 422


# ── REQ-3: score your own demand ────────────────────────────────────────────────
def test_board_has_every_zone_once(scored):
    zones = [z["zone"] for z in scored["zones"]]
    assert sorted(zones) == sorted(mp.ZONES)


def test_board_values_in_range(scored):
    for z in scored["zones"]:
        assert z["priority"] in PRIORITIES
        assert z["action"] == mp.PRIORITY_NAME[z["priority"]]
        assert 0 <= z["peak_stress_risk"] <= 1
        assert 0 <= z["expected_stress_hours"] <= 24
        probs = z["stress_probability_T1_to_T24"]
        assert len(probs) == 24 and all(0 <= p <= 1 for p in probs)
        assert z["peak_stress_risk"] == pytest.approx(max(probs), abs=1e-3)


def test_board_sorted_by_priority(scored):
    order = [z["priority"] for z in scored["zones"]]
    assert order == sorted(order)


def test_what_if_demand_is_used(scored):
    toronto = next(z for z in scored["zones"] if z["zone"] == "Toronto")
    assert toronto["demand_MW"] == 7041
    assert scored["source"] == "your demand (API)"


def test_score_hourly_rows(client, service):
    last = service.saved.index.max()
    rows = [{"Datetime": f"{last + pd.Timedelta(hours=h):%Y-%m-%d %H:00}", "Toronto": 7000 + h}
            for h in (1, 2)]
    r = client.post("/score", json={"rows": rows})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["issued"] == rows[-1]["Datetime"]
    assert next(z for z in body["zones"] if z["zone"] == "Toronto")["demand_MW"] == 7002


# ── REQ-4: invalid input is refused with a reason, never scored ─────────────────
BAD_REQUESTS = {
    "unknown zone": ({"values": {"Gotham": 5000}}, "Unknown zones"),
    "no values or rows": ({}, "Provide 'values' or 'rows'"),
    "negative MW": ({"values": {"Toronto": -5000}}, "0 MW or more"),
    "above 3x record": ({"values": {"Toronto": 1e9}}, "x the zone's record"),
    "hours 0": ({"values": {"Toronto": 7041}, "hours": 0}, "between 1 and 168"),
    "hours 169": ({"values": {"Toronto": 7041}, "hours": 169}, "between 1 and 168"),
    "text in values": ({"values": {"Toronto": "abc"}}, None),  # rejected by the request schema
    "text in rows": ({"rows": [{"Datetime": "2026-11-18 01:00", "Toronto": "abc"}]}, "must be numbers"),
    "unknown zone in rows": ({"rows": [{"Datetime": "2026-11-18 01:00", "Gotham": 5}]}, "Unknown zones"),
    "bad datetime": ({"rows": [{"Datetime": "not a date", "Toronto": 7000}]}, None),
}


@pytest.mark.parametrize("body,reason", BAD_REQUESTS.values(), ids=BAD_REQUESTS.keys())
def test_invalid_input_rejected(client, body, reason):
    r = client.post("/score", json=body)
    assert r.status_code == 422, r.text
    if reason:
        assert reason in str(r.json()["detail"])


def test_zero_mw_and_cap_edge_accepted(service):
    """0 MW and exactly 3x the record are allowed (checked without scoring)."""
    cap = api.MAX_RECORD_FACTOR * float(service.saved["Toronto"].max())
    api._check_demand(service, pd.DataFrame([{"Toronto": 0.0}, {"Toronto": cap}]))


# ── REQ-4: IESO outage ──────────────────────────────────────────────────────────
@pytest.fixture
def ieso_down(monkeypatch):
    def fail(*a, **k):
        raise urllib.error.URLError("simulated outage")
    monkeypatch.setattr(mp, "fetch_recent_ieso", fail)


def test_ieso_outage_score_ieso(client, ieso_down):
    r = client.get("/score/ieso")
    assert r.status_code == 502
    assert "IESO refresh failed" in r.json()["detail"]


def test_ieso_outage_score_with_ieso_base(client, ieso_down):
    r = client.post("/score", json={"values": {"Toronto": 7041}, "base": "ieso"})
    assert r.status_code == 502
    assert "IESO refresh failed" in r.json()["detail"]
