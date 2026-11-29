"""
LLM crew briefing – the project's bounded LLM component.

Task: turn the scored P1–P4 board (already computed by the ML core) into a short shift-handover
briefing for the dispatch supervisor. The LLM may only restate and prioritise numbers it is given.

Flow:  board JSON  →  facts (deterministic)  →  prompt  →  LLM  →  validator  →  briefing
                                                     └── any failure ──→  template briefing (fallback)

Providers (free-first, chosen by environment variables, no keys in code):
  LLM_PROVIDER=ollama   OLLAMA_HOST (default http://localhost:11434), OLLAMA_MODEL (default llama3.2:3b)
  LLM_PROVIDER=vertex   Gemini on Vertex AI via Application Default Credentials (no API key):
                        VERTEX_PROJECT, VERTEX_LOCATION (default global), GEMINI_MODEL (default gemini-2.5-flash)
  LLM_PROVIDER=gemini   GEMINI_API_KEY (Google AI Studio free tier), GEMINI_MODEL (default gemini-2.5-flash)
  LLM_PROVIDER=none     (or unset) → template only
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request

ZONES = ["Northwest", "Northeast", "Ottawa", "East", "Toronto", "Essa", "Bruce", "Southwest", "Niagara", "West"]
PRIORITIES = {"P1": "Act now", "P2": "Prepare", "P3": "Monitor", "P4": "Routine"}
MAX_WORDS = 170
TIMEOUT_S = float(os.environ.get("LLM_TIMEOUT", "40"))

SYSTEM = """You write the shift-handover briefing for an Ontario transmission dispatch supervisor.
Rules:
- Use ONLY the facts in the JSON. Never invent zones, numbers, times, crews or causes.
- Copy numbers exactly as given (risk as a whole percent like 98%, times as HH:MM).
- Order by urgency: P1 zones first, then P2, then one line summarising P3/P4.
- For every P1 and P2 zone, say its priority code (P1/P2), its peak risk, its peak time and what the crew does.
- Do not recommend actions that are not in the facts. Do not mention weather or causes.
- Plain text, 3 to 6 short bullet lines starting with "- ", under 150 words. No headings, no markdown bold."""


# ── facts ─────────────────────────────────────────────────────────────────────
class BoardError(ValueError):
    """The board is not something the briefing may be written from (refuse → no LLM call)."""


def facts_from_result(result: dict) -> dict:
    """Validate the scored board and reduce it to the facts the LLM is allowed to use."""
    if not isinstance(result, dict) or not isinstance(result.get("zones"), list) or not result["zones"]:
        raise BoardError("board has no zones")
    zones, seen = [], set()
    for z in result["zones"]:
        name, pr = z.get("zone"), z.get("priority")
        if name not in ZONES:
            raise BoardError(f"unknown zone {name!r}")
        if name in seen:
            raise BoardError(f"zone {name} appears twice")
        if pr not in PRIORITIES:
            raise BoardError(f"zone {name} has invalid priority {pr!r}")
        risk = z.get("peak_stress_risk")
        if not isinstance(risk, (int, float)) or not 0 <= risk <= 1:
            raise BoardError(f"zone {name} has invalid risk {risk!r}")
        seen.add(name)
        crew = z.get("crew") or {}
        zones.append({
            "zone": name, "priority": pr, "action": PRIORITIES[pr],
            "peak_risk": f"{round(risk * 100)}%",
            "expected_stress_hours": round(float(z.get("expected_stress_hours", 0)), 1),
            "peak_time": str(z.get("predicted_peak", ""))[11:16],
            "stress_now": bool(z.get("stress_now")),
            "crew": crew.get("status", "No crew needed"),
            "crew_mode": crew.get("mode", "-"),
            "inspection": crew.get("inspection", "-"),
        })
    order = {p: i for i, p in enumerate(PRIORITIES)}
    zones.sort(key=lambda r: (order[r["priority"]], -int(r["peak_risk"][:-1])))
    return {"issued": result.get("issued", ""), "zones": zones}


# ── deterministic fallback ────────────────────────────────────────────────────
def template_briefing(facts: dict) -> str:
    lines = []
    for z in facts["zones"]:
        if z["priority"] in ("P1", "P2"):
            now = "stress already under way; " if z["stress_now"] else ""
            lines.append(f"- {z['zone']} – {z['priority']} {z['action']}: peak risk {z['peak_risk']} at "
                         f"{z['peak_time']}, about {z['expected_stress_hours']} h of stress expected; {now}"
                         f"crew: {z['crew']}.")
    rest = [z for z in facts["zones"] if z["priority"] in ("P3", "P4")]
    p3 = [z["zone"] for z in rest if z["priority"] == "P3"]
    p4 = [z["zone"] for z in rest if z["priority"] == "P4"]
    if not lines:
        top = facts["zones"][0]
        lines.append(f"- No zone needs a crew. Highest risk: {top['zone']} at {top['peak_risk']} ({top['priority']}).")
    if p3:
        lines.append(f"- P3 Monitor (SCADA review every 2 h): {', '.join(p3)}.")
    if p4:
        lines.append(f"- P4 Routine: {', '.join(p4)}.")
    return "\n".join(lines)


# ── prompt + providers ────────────────────────────────────────────────────────
def build_prompt(facts: dict) -> str:
    return f"Board facts (JSON):\n{json.dumps(facts, ensure_ascii=False)}\n\nWrite the briefing."


def _post(url: str, body: dict, headers: dict | None = None) -> dict:
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
        return json.loads(r.read())


def _adc_token() -> str:
    """Access token from Application Default Credentials (Cloud Run service account, or
    `gcloud auth application-default login` on a laptop). No API key involved."""
    import google.auth
    import google.auth.transport.requests
    creds, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
    creds.refresh(google.auth.transport.requests.Request())
    return creds.token


def provider() -> str:
    p = os.environ.get("LLM_PROVIDER", "").lower()
    if p in ("ollama", "gemini", "vertex"):
        return p
    return "gemini" if os.environ.get("GEMINI_API_KEY") else "none"


def model_name() -> str:
    p = provider()
    if p == "ollama":
        return os.environ.get("OLLAMA_MODEL", "llama3.2:3b")
    if p in ("gemini", "vertex"):
        return os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
    return "-"


def call_llm(prompt: str) -> str:
    p = provider()
    if p == "ollama":
        host = os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
        out = _post(f"{host}/api/chat", {"model": model_name(), "stream": False,
                                          "options": {"temperature": 0.1, "seed": 7},
                                          "messages": [{"role": "system", "content": SYSTEM},
                                                       {"role": "user", "content": prompt}]})
        return out["message"]["content"]
    thinking = ({"thinkingBudget": 0} if model_name().startswith("gemini-2.5")
                else {"thinkingLevel": "low"})                       # Gemini 3 uses thinking levels
    body = {"systemInstruction": {"parts": [{"text": SYSTEM}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.1, "maxOutputTokens": 2048, "thinkingConfig": thinking}}
    if p == "gemini":
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name()}:generateContent"
        out = _post(url, body, {"x-goog-api-key": os.environ["GEMINI_API_KEY"]})
    elif p == "vertex":
        project = os.environ.get("GOOGLE_CLOUD_PROJECT") or os.environ["VERTEX_PROJECT"]
        loc = os.environ.get("VERTEX_LOCATION", "global")
        host = "aiplatform.googleapis.com" if loc == "global" else f"{loc}-aiplatform.googleapis.com"
        url = (f"https://{host}/v1/projects/{project}/locations/{loc}/publishers/google/models/"
               f"{model_name()}:generateContent")
        out = _post(url, body, {"Authorization": f"Bearer {_adc_token()}"})
    else:
        raise RuntimeError("no LLM configured")
    return "".join(part.get("text", "") for part in out["candidates"][0]["content"]["parts"])
    raise RuntimeError("no LLM configured")


# ── validator ─────────────────────────────────────────────────────────────────
def validate(text: str, facts: dict) -> list[str]:
    """Return the reasons to reject the LLM text (empty list = accepted)."""
    problems = []
    t = (text or "").strip()
    if not t:
        return ["empty output"]
    if len(t.split()) > MAX_WORDS:
        problems.append(f"too long ({len(t.split())} words > {MAX_WORDS})")
    by_zone = {z["zone"]: z for z in facts["zones"]}

    # every percentage must be a peak risk on the board
    allowed_pct = {int(z["peak_risk"][:-1]) for z in facts["zones"]}
    for m in re.findall(r"(\d{1,3}(?:\.\d+)?)\s?%", t):
        if round(float(m)) not in allowed_pct:
            problems.append(f"percentage {m}% is not on the board")

    # every clock time must be the peak time of a zone named on the same line (or of any zone if none is named)
    issued_t = str(facts.get("issued", ""))[11:16]
    all_t = {z["peak_time"] for z in facts["zones"]}
    for line in t.splitlines():
        named = [z for z in ZONES if re.search(rf"\b{z}\b", line)]
        allowed_t = ({by_zone[z]["peak_time"] for z in named} if named else all_t) | {issued_t}
        for m in re.findall(r"\b([01]?\d|2[0-3]):([0-5]\d)\b", line):
            hhmm = f"{int(m[0]):02d}:{m[1]}"
            if hhmm not in allowed_t:
                problems.append(f"time {hhmm} does not match the peak time of "
                                f"{' / '.join(named) if named else 'any zone'}")

    # a zone named next to a priority code must carry that priority
    zone_re = re.compile(r"\b(" + "|".join(ZONES) + r")\b")
    for line in t.splitlines():
        hits = list(zone_re.finditer(line))
        for i, m in enumerate(hits):
            zone = m.group(1)
            stop = hits[i + 1].start() if i + 1 < len(hits) else len(line)
            window = line[m.end():min(stop, m.end() + 40)]
            first = re.search(r"\bP([1-4])\b", window)
            if not first:
                continue
            # a grouped label such as "P3 or P4" / "P3/P4" counts if the zone's priority is one of them
            group = re.match(r"\bP[1-4](?:\s*(?:or|/|and|,)\s*P[1-4])*", window[first.start():])
            codes = set(re.findall(r"P[1-4]", group.group(0)))
            if by_zone[zone]["priority"] not in codes:
                problems.append(f"{zone} labelled {'/'.join(sorted(codes))} but board says "
                                f"{by_zone[zone]['priority']}")

    # coverage: every P1 and P2 zone must be mentioned
    for z in facts["zones"]:
        if z["priority"] in ("P1", "P2") and not re.search(rf"\b{z['zone']}\b", t):
            problems.append(f"{z['priority']} zone {z['zone']} is missing")

    # no invented zones: capitalised place-like words followed by a priority code must be real zones
    for m in re.finditer(r"\b([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)\s*(?:[–—:-]|\()\s*P[1-4]\b", t):
        if m.group(1) not in ZONES:
            problems.append(f"unknown zone {m.group(1)!r}")
    return sorted(set(problems))


# ── entry point ───────────────────────────────────────────────────────────────
def generate_briefing(result: dict, llm=call_llm) -> dict:
    """Always returns a briefing. source = 'llm' (validated) or 'template' (fallback), with the reason."""
    facts = facts_from_result(result)              # raises BoardError for boards we must refuse
    fallback = template_briefing(facts)
    if llm is call_llm and provider() == "none":
        return {"text": fallback, "source": "template", "reasons": ["no LLM configured"], "model": "-"}
    try:
        text = llm(build_prompt(facts))
    except Exception as e:  # any provider, auth, network or response-shape failure → template fallback
        return {"text": fallback, "source": "template", "reasons": [f"LLM call failed: {type(e).__name__}: {e}"],
                "model": model_name()}
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text or "").strip()
    problems = validate(text, facts)
    if problems:
        return {"text": fallback, "source": "template", "reasons": problems, "model": model_name(),
                "rejected_llm_text": text}
    return {"text": text, "source": "llm", "reasons": [], "model": model_name()}
