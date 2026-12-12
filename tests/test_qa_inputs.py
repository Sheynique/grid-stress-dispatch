"""
The QA input files in tests/qa_inputs/ do what the QA plan says they do (QA-05, QA-06, QA-15, QA-16).
Run:  python -m pytest tests/test_qa_inputs.py -v
"""
import json
import os

import pandas as pd
import pytest
from fastapi.testclient import TestClient

import api
from scoring_service import ScoringService

QA = os.path.join(os.path.dirname(__file__), "qa_inputs")


def read(name):
    with open(os.path.join(QA, name), "rb") as f:
        return f.read()


def test_bad_csv_cannot_be_read():
    # service.py shows "Couldn't read the file (…)" for exactly this exception path
    with pytest.raises(Exception):
        ScoringService.parse_upload("bad.csv", read("bad.csv"))


def test_good_rows_csv_parses_to_hourly_rows():
    df = ScoringService.parse_upload("good_rows.csv", read("good_rows.csv"))
    assert isinstance(df.index, pd.DatetimeIndex) and len(df) == 2
    assert list(df.columns) == ["Toronto", "Ottawa"]


def test_one_hour_json_is_placed_after_the_last_hour(service):
    df = ScoringService.parse_upload("good_one_hour.json", read("good_one_hour.json"))
    assert not isinstance(df.index, pd.DatetimeIndex)        # no Datetime → app places it
    base = service.history("saved")
    new = service.hours_from_values(base, df.iloc[0].to_dict(), 1)
    assert new.index[0] == base.index.max() + pd.Timedelta(hours=1)
    assert new.loc[new.index[0], "Toronto"] == 12000


def test_api_negative_body_is_rejected(service, monkeypatch):
    monkeypatch.setattr(api, "API_KEY", None)
    r = TestClient(api.app).post("/score", json=json.loads(read("api_negative.json")))
    assert r.status_code == 422 and "0 MW or more" in r.json()["detail"]
