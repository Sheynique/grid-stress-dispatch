"""
Live smoke test of the DEPLOYED API (Cloud Run). Optional: the graded path is the local app.

    $env:API_URL = "https://grid-stress-api-....run.app"
    $env:API_KEY = "<key printed by deploy.ps1>"      # never commit it
    python tests/smoke_live.py

Writes a dated evidence log to tests/evidence/ (the key is never written) and exits 1 if any check fails.
Uses only the Python standard library.
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.request

URL = os.environ.get("API_URL", "").rstrip("/")
KEY = os.environ.get("API_KEY", "")
if not URL:
    sys.exit("Set API_URL to the deployed API address (and API_KEY to its key).")
QA = os.path.join(os.path.dirname(__file__), "qa_inputs")
ZONES = ["Northwest", "Northeast", "Ottawa", "East", "Toronto", "Essa", "Bruce", "Southwest", "Niagara", "West"]


def call(method, path, body=None, key=None):
    headers = {"Content-Type": "application/json"}
    if key:
        headers["X-API-Key"] = key
    req = urllib.request.Request(URL + path, method=method, headers=headers,
                                 data=json.dumps(body).encode() if body is not None else None)
    t = time.time()
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            code, text = r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        code, text = e.code, e.read().decode()
    try:
        data = json.loads(text)
    except ValueError:
        data = text
    return code, data, round(time.time() - t, 1)


def load(name):
    with open(os.path.join(QA, name)) as f:
        return json.load(f)


def board_ok(d):
    zones = d.get("zones") if isinstance(d, dict) else None
    return (isinstance(zones, list) and all(isinstance(z, dict) for z in zones)
            and sorted(z.get("zone") for z in zones) == sorted(ZONES))


CHECKS = [  # id, description, method, path, body, send key?, test(code, data)
    ("LIVE-1", "Health check", "GET", "/health", None, False,
     lambda c, d: c == 200 and d.get("status") == "ok"),
    ("LIVE-2", "No API key is refused (QA-14)", "POST", "/score", {"values": {"Toronto": 7041}}, False,
     lambda c, d: c == 401),
    ("LIVE-3", "What-if Toronto 12000 MW returns a full board (QA-15)", "POST", "/score",
     load("api_what_if.json"), True, lambda c, d: c == 200 and board_ok(d)),
    ("LIVE-4", "Negative demand is refused (QA-16)", "POST", "/score", load("api_negative.json"), True,
     lambda c, d: c == 422),
    ("LIVE-5", "Unknown zone is refused", "POST", "/score", {"values": {"Gotham": 5000}}, True,
     lambda c, d: c == 422),
    ("LIVE-6", "Latest IESO data returns a full board (or 502 if IESO is down)", "GET", "/score/ieso", None, True,
     lambda c, d: (c == 200 and board_ok(d)) or c == 502),
]

lines = [f"# Live smoke test – {dt.datetime.now():%Y-%m-%d %H:%M}", "",
         f"API: `{URL}` · key sent: {'yes' if KEY else 'no'} (value not recorded)", "",
         "| ID | Check | HTTP | Time (s) | Result | Detail |", "|---|---|---|---|---|---|"]
failed = 0
for cid, what, method, path, body, use_key, ok in CHECKS:
    code, data, secs = call(method, path, body, KEY if use_key else None)
    passed = ok(code, data)
    failed += not passed
    if board_ok(data) and "issued" in data:
        detail = f"issued {data['issued']}; " + ", ".join(f"{z['zone']} {z['priority']}" for z in data["zones"][:3]) + " …"
    else:
        detail = str(data.get("detail", data) if isinstance(data, dict) else data)[:120]
    detail = detail.replace("|", "/").replace("\n", " ")
    lines.append(f"| {cid} | {what} | {code} | {secs} | {'PASS' if passed else 'FAIL'} | {detail} |")
    print(f"{cid} {'PASS' if passed else 'FAIL'}  HTTP {code}  {what}")

lines += ["", f"**{len(CHECKS) - failed}/{len(CHECKS)} passed**"]
os.makedirs(os.path.join(os.path.dirname(__file__), "evidence"), exist_ok=True)
out = os.path.join(os.path.dirname(__file__), "evidence", f"live_smoke_{dt.datetime.now():%Y%m%d_%H%M}.md")
with open(out, "w", encoding="utf8") as f:
    f.write("\n".join(lines) + "\n")
print(f"\n{len(CHECKS) - failed}/{len(CHECKS)} passed · evidence saved to {out}")
sys.exit(1 if failed else 0)
