"""
Scoring core and crew rules (scoring_service.py, mvp_pipeline.py, dispatch.py).

Covers REQ-1 (a full P1–P4 board), REQ-2 (every P1 zone gets a crew, a late crew or a crew
escalation), QA-03 (priority matches the matrix), QA-05 (what-if raises risk) and
ADR 0001 (saved priority cut-offs are 30/70/92, per issue hour).
Terms follow GLOSSARY.md.
Run:  python -m pytest tests/test_scoring.py -v
"""
import json
import os

import pandas as pd
import pytest

import dispatch as dp
import mvp_pipeline as mp

ART = os.environ["ARTIFACTS"]
CREW_LABELS = ("Own LDC crew", "Internal transfer", "Mutual aid")
ESCALATION = "ESCALATE – contractor / regional coordination"


@pytest.fixture(scope="module")
def saved_board(service):
    """Board for the last hour of the saved history (same input every run → repeatable)."""
    return service.score(service.history("saved"))


# ── ADR 0001: priority cut-offs ─────────────────────────────────────────────────
def test_priority_cut_offs_match_adr():
    meta = json.load(open(os.path.join(ART, "meta.json")))
    assert meta["priority_qs"] == [0.30, 0.70, 0.92]
    bins = meta["bins_by_issue_hour"]
    assert sorted(int(h) for h in bins) == list(range(24)), "one calibration per issue hour"
    for sev, per in bins.values():
        assert len(sev) == len(per) == 3
        assert sev == sorted(sev) and per == sorted(per)


def test_every_zone_has_24_horizon_models(service):
    assert sorted(service.models) == sorted(mp.ZONES)
    for z, by_h in service.models.items():
        assert sorted(by_h) == list(range(1, 25)), z


# ── REQ-1 / QA-03: the board ────────────────────────────────────────────────────
def test_board_covers_every_zone_once(saved_board):
    board, plan, probs = saved_board
    assert sorted(board["zone"]) == sorted(mp.ZONES)
    assert sorted(plan["zone"]) == sorted(mp.ZONES)
    assert sorted(probs) == sorted(mp.ZONES)


def test_priority_follows_the_matrix(saved_board):
    board, _, _ = saved_board
    for _, r in board.iterrows():
        expected = mp.PRIORITY[r["severity"]][mp.PER_LABELS.index(r["persistence"])]
        assert r["priority"] == expected, r["zone"]
        assert r["action"] == mp.PRIORITY_NAME[r["priority"]]


def test_risk_and_stress_hours_come_from_the_24_probabilities(saved_board):
    board, _, probs = saved_board
    for _, r in board.iterrows():
        p = probs[r["zone"]]
        assert len(p) == 24 and p.between(0, 1).all()
        assert r["severity_prob"] == pytest.approx(p.max())
        assert r["expected_hrs"] == pytest.approx(p.sum())
        assert 0 <= r["peak_offset_h"] - 1 < 24


# ── REQ-2: crew coverage (stakeholder's key requirement, QA-04) ─────────────────
def assert_req2(plan):
    for _, r in plan.iterrows():
        status = r["status"]
        if r["priority"] == "P1":
            has_crew = any(k in status for k in CREW_LABELS)
            assert has_crew or status == ESCALATION, f"{r['zone']}: P1 with '{status}'"
            if has_crew and r["on_time"] is False:
                assert status.endswith("(LATE)"), f"{r['zone']}: late crew not marked"
        if r["priority"] in ("P3", "P4"):
            assert status == "No crew needed", f"{r['zone']}: {r['priority']} given '{status}'"


def test_req2_on_saved_board(saved_board):
    assert_req2(saved_board[1])


def board_row(zone, pr, issued="2026-11-18 06:00", peak_h=10, onset_h=None, now=0, persistence="Sustained"):
    t = pd.Timestamp(issued)
    return {"zone": zone, "priority": pr, "severity_prob": 0.95, "persistence": persistence,
            "issued": t, "peak_hour": t + pd.Timedelta(hours=peak_h),
            "onset_h": onset_h if onset_h is not None else peak_h, "stress_now": now}


def quiet_board(**overrides):
    """All zones P4, then the given zones set to the given rows."""
    rows = {z: board_row(z, "P4") for z in mp.ZONES}
    rows.update(overrides)
    return pd.DataFrame(rows.values())


def status_of(plan, zone):
    return plan.set_index("zone").loc[zone]


def test_p1_with_no_crews_anywhere_is_a_crew_escalation():
    board = quiet_board(Toronto=board_row("Toronto", "P1"), Ottawa=board_row("Ottawa", "P2"))
    plan, _ = dp.route_day(board, crews={z: 0 for z in mp.ZONES})
    assert status_of(plan, "Toronto")["status"] == ESCALATION
    assert status_of(plan, "Ottawa")["status"] == "Deferred – no LDC crew free"   # P2 is never escalated
    assert_req2(plan)


def test_p1_already_in_stress_gets_a_crew_now():
    board = quiet_board(Bruce=board_row("Bruce", "P1", now=1))
    r = status_of(dp.route_day(board)[0], "Bruce")
    assert r["mode"] == "Immediate response"
    assert r["status"].startswith("Respond now – ")


def test_p1_late_crew_counts_and_is_marked_late():
    # onset in 1 h: the crew must be on site 2 h before onset, which is already past → late
    board = quiet_board(Northwest=board_row("Northwest", "P1", peak_h=3, onset_h=1))
    plan, _ = dp.route_day(board)
    r = status_of(plan, "Northwest")
    assert not r["on_time"]
    assert r["status"].endswith("(LATE)")
    assert_req2(plan)


def test_p1_with_time_to_spare_is_on_time():
    board = quiet_board(Toronto=board_row("Toronto", "P1", peak_h=12, onset_h=10))
    r = status_of(dp.route_day(board)[0], "Toronto")
    assert r["mode"] == "Pre-position" and r["on_time"]
    assert r["status"] == "Own LDC crew"


def test_mutual_aid_only_for_p1():
    # Bruce has no own crew; its LDC has no other zone, so only mutual aid can help
    crews = {**dp.DEFAULT_CREWS, "Bruce": 0}
    p1 = status_of(dp.route_day(quiet_board(Bruce=board_row("Bruce", "P1")), crews=crews)[0], "Bruce")
    p2 = status_of(dp.route_day(quiet_board(Bruce=board_row("Bruce", "P2")), crews=crews)[0], "Bruce")
    assert p1["status"].startswith("Mutual aid from")
    assert p2["status"] == "Deferred – no LDC crew free"


# ── QA-05: a what-if with much higher demand raises that zone's risk ───────────
def test_what_if_higher_demand_raises_risk(service):
    """Same next hour scored twice: Toronto held at its last value vs Toronto at 12000 MW."""
    base = service.history("saved")

    def toronto_risk(mw):
        demand = service.add_hours(base, service.hours_from_values(base, {"Toronto": mw}, 1))
        board, _, _ = service.score(demand)
        return board.set_index("zone").loc["Toronto", "severity_prob"]

    before, after = toronto_risk(float(base["Toronto"].iloc[-1])), toronto_risk(12000)
    assert after > before, f"Toronto peak risk {before:.3f} → {after:.3f}"
