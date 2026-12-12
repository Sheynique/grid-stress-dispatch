"""D8: the IESO yearly download retries dropped connections and never silently skips a published year."""
from urllib.error import HTTPError

import pandas as pd
import pytest

import mvp_pipeline as mp

YEAR_ROWS = pd.DataFrame({"Date": ["2026-12-10"], "Hour": [1], "Toronto": [6000]})


@pytest.fixture
def fake_ieso(monkeypatch):
    """Replace the download with a script: per year, a list of outcomes (Exception → raised, else returned)."""
    calls = {}
    script = {}

    def read_csv(url, skiprows=0):
        y = int(url.rsplit("_", 1)[1].split(".")[0])
        calls[y] = calls.get(y, 0) + 1
        outcome = script[y].pop(0) if len(script[y]) > 1 else script[y][0]
        if isinstance(outcome, Exception):
            raise outcome
        return outcome.assign(Year=y)

    monkeypatch.setattr(mp.pd, "read_csv", read_csv)
    monkeypatch.setattr(mp.time, "sleep", lambda s: None)
    return script, calls


def dropped():
    return ConnectionError("Remote end closed connection without response")


def not_found(y):
    return HTTPError(mp.ZONAL_URL.format(y), 404, "Not Found", {}, None)


def test_dropped_connection_is_retried(fake_ieso):
    script, calls = fake_ieso
    script.update({2025: [YEAR_ROWS], 2026: [dropped(), YEAR_ROWS]})
    raw = mp.load_raw(2025, 2026)
    assert sorted(raw["Year"]) == [2025, 2026]
    assert calls[2026] == 2


def test_year_that_keeps_failing_raises_instead_of_being_skipped(fake_ieso):
    script, calls = fake_ieso
    script.update({2025: [YEAR_ROWS], 2026: [dropped()]})
    with pytest.raises(RuntimeError, match="2026"):
        mp.load_raw(2025, 2026)
    assert calls[2026] == mp.DOWNLOAD_ATTEMPTS


def test_unpublished_year_404_is_skipped_without_retry(fake_ieso):
    script, calls = fake_ieso
    script.update({2026: [YEAR_ROWS], 2027: [not_found(2027)]})
    raw = mp.load_raw(2026, 2027)
    assert list(raw["Year"]) == [2026]
    assert calls[2027] == 1


def test_no_year_at_all_raises(fake_ieso):
    script, _ = fake_ieso
    script.update({2027: [not_found(2027)]})
    with pytest.raises(RuntimeError, match="No IESO"):
        mp.load_raw(2027, 2027)
