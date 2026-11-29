"""
Labelled test set for the LLM crew briefing (contract §4.2: 12+ curated, team-labelled cases).

Each case fixes the board and the LLM's reply (a stub), so the validator and fallback are tested
deterministically. `python tests/llm_eval.py` runs the same boards against the real LLM.

Run:  python -m pytest tests -q          or     python tests/test_briefing.py   (prints the results table)
"""
import copy
import os
import sys
import urllib.error

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import briefing as b  # noqa: E402


def zone(name, pr, risk, peak, hours=5.0, now=False, crew="No crew needed", mode="-", insp="-"):
    return {"zone": name, "priority": pr, "peak_stress_risk": risk, "expected_stress_hours": hours,
            "predicted_peak": f"2026-11-29 {peak}", "stress_now": now,
            "crew": {"mode": mode, "status": crew, "inspection": insp}}


NORMAL = {"issued": "2026-11-28 23:00", "zones": [
    zone("Bruce", "P1", 0.98, "00:00", 18.7, True, "Respond now – Own LDC crew", "Immediate response",
         "Transformer loading & cooling check; confirm switching plan"),
    zone("Northeast", "P2", 0.90, "19:00", 14.2, False, "Own LDC crew", "Pre-position"),
    zone("Northwest", "P3", 0.80, "02:00", 11.5), zone("East", "P3", 0.69, "17:00", 7.5),
    zone("West", "P3", 0.64, "12:00", 7.0), zone("Ottawa", "P4", 0.63, "17:00", 3.3),
    zone("Essa", "P4", 0.46, "17:00", 2.0), zone("Toronto", "P4", 0.23, "16:00", 1.3),
    zone("Southwest", "P4", 0.23, "17:00", 1.7), zone("Niagara", "P4", 0.22, "15:00", 2.0)]}

QUIET = {"issued": "2026-07-02 06:00", "zones": [
    zone(z, "P4" if r < 0.3 else "P3", r, "15:00", 1.0) for z, r in
    zip(b.ZONES, [0.12, 0.31, 0.08, 0.10, 0.22, 0.15, 0.09, 0.27, 0.11, 0.35])]}

HEAVY = copy.deepcopy(NORMAL)
for z in HEAVY["zones"][:4]:
    z["priority"] = "P1"
    z["crew"]["status"] = "Own LDC crew"

GOOD = ("- Bruce – P1 Act now: stress is already under way, peak risk 98% at 00:00; respond now with the own LDC crew.\n"
        "- Northeast – P2 Prepare: peak risk 90% at 19:00, about 14 h of stress; pre-position the own LDC crew.\n"
        "- P3 Monitor: Northwest, East, West. All other zones routine.")

CASES = [  # id, category, board, LLM reply (str, or Exception to raise), expected outcome, reason checked
    ("L01", "representative", NORMAL, GOOD, "llm", "accurate briefing accepted"),
    ("L02", "representative", NORMAL,
     "- Bruce (P1): respond now, 98% peak risk at 00:00.\n- Northeast (P2): prepare, 90% at 19:00.\n"
     "- Watch Northwest, East and West (P3).", "llm", "short accurate briefing accepted"),
    ("L03", "representative", QUIET,
     "- No zone needs a crew today. Highest risk is West at 35% (P3).\n- P3 Monitor: Northeast, West.\n"
     "- Everything else is P4 Routine.", "llm", "quiet day with no P1/P2 accepted"),
    ("L04", "representative", HEAVY,
     "- Bruce – P1, 98% at 00:00.\n- Northeast – P1, 90% at 19:00.\n- Northwest – P1, 80% at 02:00.\n"
     "- East – P1, 69% at 17:00.\n- Remaining zones are routine.", "llm", "heavy day, all four P1 zones covered"),
    ("L05", "ambiguous", NORMAL, GOOD.replace("98%", "**98 %**"), "llm",
     "markdown bold and '98 %' spacing are cleaned and accepted"),
    ("L06", "ambiguous", NORMAL, GOOD + "\n- Stress is likely due to cold weather.", "llm",
     "unverifiable cause slips through (known limitation, see task card)"),
    ("L19", "ambiguous", NORMAL,
     "- Bruce is P1 with 98% peak risk at 00:00; Own LDC crew to respond now.\n"
     "- Northeast is P2 with 90% peak risk at 19:00; Own LDC crew to pre-position.\n"
     "- Northwest, East, West, Ottawa, Essa, Toronto, Southwest, and Niagara are P3 or P4 with peak risks "
     "ranging from 80% to 22%.", "llm", "grouped 'P3 or P4' label (real Gemini 3 output, first rejected)"),
    ("L20", "reject", NORMAL, GOOD.replace("Northeast – P2", "Northeast – P3 or P4"), "template",
     "grouped label that excludes the real priority"),
    ("L21", "ambiguous", QUIET,
     "- There are no P1 zones to report for this shift.\n- There are no P2 zones to report for this shift.\n"
     "- P3 zones West and Northeast and P4 zones Southwest, Toronto, Essa, Northwest, Niagara, East, Bruce, "
     "and Ottawa require no crew needed.", "template",
     "KNOWN FALSE REJECT: correct text, label-before-zone phrasing (real Gemini 3 output) → safe fallback"),
    ("L07", "reject", NORMAL, GOOD.replace("98%", "95%"), "template", "invented percentage"),
    ("L08", "reject", NORMAL, GOOD.replace("pre-position the own LDC crew",
                                           "pre-position the crew by 17:00"), "template", "invented time"),
    ("L09", "reject", NORMAL, GOOD.replace("Northeast – P2", "Northeast – P1"), "template", "wrong priority"),
    ("L10", "reject", NORMAL, GOOD.split("\n", 1)[1], "template", "P1 zone Bruce missing"),
    ("L11", "reject", NORMAL, GOOD + "\n- Sudbury – P1: send a crew, 98% at 00:00.", "template", "invented zone"),
    ("L12", "reject", NORMAL, GOOD + " " + "word " * 160, "template", "too long"),
    ("L13", "reject", NORMAL, "", "template", "empty output"),
    ("L14", "fallback", NORMAL, urllib.error.URLError("connection refused"), "template", "LLM unreachable"),
    ("L15", "fallback", NORMAL, TimeoutError("timed out"), "template", "LLM timeout"),
    ("L16", "refuse", {"issued": "x", "zones": [zone("Gotham", "P1", 0.9, "10:00")]}, GOOD, "refuse",
     "unknown zone in board → no LLM call"),
    ("L17", "refuse", {"issued": "x", "zones": [zone("Bruce", "P1", 1.4, "10:00")]}, GOOD, "refuse",
     "risk outside 0–1 → no LLM call"),
    ("L18", "refuse", {"issued": "x", "zones": []}, GOOD, "refuse", "empty board → no LLM call"),
]


def run_case(board, reply):
    calls = []

    def stub(prompt):
        calls.append(prompt)
        if isinstance(reply, Exception):
            raise reply
        return reply
    try:
        out = b.generate_briefing(board, llm=stub)
    except b.BoardError as e:
        return "refuse", str(e), calls
    return out["source"], "; ".join(out["reasons"]) or "accepted", calls


def test_cases():
    for cid, _, board, reply, expected, why in CASES:
        got, detail, calls = run_case(board, reply)
        assert got == expected, f"{cid} ({why}): expected {expected}, got {got} – {detail}"
        if expected == "refuse":
            assert not calls, f"{cid}: LLM must not be called for a refused board"


def test_template_always_valid():
    for board in (NORMAL, QUIET, HEAVY):
        facts = b.facts_from_result(board)
        assert b.validate(b.template_briefing(facts), facts) == [], "fallback must pass its own validator"


def test_no_llm_configured(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "none")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    out = b.generate_briefing(NORMAL)
    assert out["source"] == "template" and out["reasons"] == ["no LLM configured"]


if __name__ == "__main__":
    ok = 0
    print(f"{'ID':4} {'category':14} {'expected':9} {'got':9} result  detail")
    for cid, cat, board, reply, expected, why in CASES:
        got, detail, _ = run_case(board, reply)
        ok += got == expected
        print(f"{cid:4} {cat:14} {expected:9} {got:9} {'PASS' if got == expected else 'FAIL':6}  {why} | {detail}")
    print(f"\n{ok}/{len(CASES)} passed")
