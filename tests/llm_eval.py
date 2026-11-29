"""
Run the real LLM on the curated boards and record how often its briefing passes the validator.

    set LLM_PROVIDER=ollama   (or gemini + GEMINI_API_KEY)
    python tests/llm_eval.py [runs_per_board]

Writes tests/llm_eval_results.csv (one row per run: board, accepted?, reasons, LLM text) for the task card.
"""
import csv
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import briefing as b  # noqa: E402
from test_briefing import HEAVY, NORMAL, QUIET  # noqa: E402

if b.provider() == "none":
    sys.exit("No LLM configured: set LLM_PROVIDER=ollama, or GEMINI_API_KEY for the Gemini free tier.")

runs = int(sys.argv[1]) if len(sys.argv) > 1 else 3
out_path = os.path.join(os.path.dirname(__file__), "llm_eval_results.csv")
rows, ok = [], 0
for name, board in [("normal", NORMAL), ("quiet", QUIET), ("heavy", HEAVY)]:
    for i in range(runs):
        r = b.generate_briefing(board)
        passed = r["source"] == "llm"
        ok += passed
        rows.append({"time": dt.datetime.now().isoformat(timespec="seconds"), "provider": b.provider(),
                     "model": r["model"], "board": name, "run": i + 1, "accepted": passed,
                     "reasons": "; ".join(r["reasons"]),
                     "llm_text": r.get("rejected_llm_text", r["text"] if passed else "")})
        print(f"{name:7} run {i + 1}: {'ACCEPTED' if passed else 'REJECTED → template'}  {'; '.join(r['reasons'])}")
with open(out_path, "w", newline="", encoding="utf8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(f"\n{ok}/{len(rows)} LLM briefings accepted by the validator · saved {out_path}")
