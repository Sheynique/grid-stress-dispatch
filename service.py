"""
Grid Stress & Maintenance Dispatch Assistant – Streamlit dashboard
Styled after the Data Pipeline Report: one finding per chart title, grey bars with the
result that matters in blue, and the KPI scorecard from the 2026 backtest.

Pages (sidebar):
  * Today's board     – latest IESO zonal demand → P1–P4 board, 24 h outlook, priority matrix, crew plan.
  * Score my demand   – type MW per zone, or upload a CSV/JSON of hourly readings.
  * 2026 backtest     – the report's results: KPI scorecard and the key comparison charts.

API-style links (the page shows only the JSON response):
  ?mode=ieso&format=json
  ?mode=score&Toronto=7041&Ottawa=1001&hours=1&format=json
"""
import json
import os

import altair as alt
import pandas as pd
import pydeck as pdk
import streamlit as st

import briefing as bf
import dispatch as dp
import mvp_pipeline as mp
from scoring_service import ZONES, ScoringService

ART = os.environ.get("ARTIFACTS", "artifacts")
st.set_page_config(page_title="Grid Stress Dispatch Assistant", page_icon="⚡", layout="wide")

# ── report look ───────────────────────────────────────────────────────────────
BLUE, GREY, LIGHT, INK, MUTED = "#2B7BD8", "#C4C3B7", "#E2E1DC", "#1F1F1F", "#6B6B6B"
PR_NAME = mp.PRIORITY_NAME
PR_COLOR = {"P1": BLUE, "P2": "#8DB8EA", "P3": GREY, "P4": LIGHT}

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, .stDataFrame {{ font-family: 'Inter', sans-serif; }}
.block-container {{ padding-top: 2rem; max-width: 1200px; }}
h1 {{ font-weight: 700; letter-spacing: -0.02em; }}
.byline {{ color: {MUTED}; font-size: 0.9rem; margin-top: -0.6rem; }}
.headline {{ font-size: 1.45rem; font-weight: 600; line-height: 1.3; margin: 0.4rem 0 0.1rem; }}
.sub {{ color: {MUTED}; font-size: 0.92rem; margin-bottom: 1rem; }}
.tiles {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; margin: 0.4rem 0 1.4rem; }}
@media (max-width: 700px) {{ .tiles {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
.tile {{ border: 1px solid rgba(128,128,128,0.25); border-radius: 10px; padding: 14px 16px; }}
.tile .k {{ font-size: 0.8rem; color: {MUTED}; text-transform: uppercase; letter-spacing: 0.04em; }}
.tile .v {{ font-size: 2rem; font-weight: 700; line-height: 1.15; }}
.tile .n {{ font-size: 0.85rem; color: {MUTED}; }}
.tile.hot {{ background: {BLUE}; border-color: {BLUE}; }}
.tile.hot .k, .tile.hot .v, .tile.hot .n {{ color: #fff; }}
.matrix {{ border-collapse: collapse; width: 100%; font-size: 0.85rem; }}
.matrix th {{ color: {MUTED}; font-weight: 500; padding: 6px; text-align: center; }}
.matrix th.row {{ text-align: right; }}
.matrix td {{ border: 2px solid transparent; border-radius: 6px; padding: 8px 6px; text-align: center;
              vertical-align: top; height: 58px; }}
.matrix td .p {{ font-weight: 700; font-size: 0.8rem; }}
.matrix td .z {{ font-size: 0.78rem; line-height: 1.25; }}
.source {{ color: {MUTED}; font-size: 0.78rem; margin-top: -0.4rem; margin-bottom: 1.2rem; }}
</style>""", unsafe_allow_html=True)


@alt.theme.register("report", enable=True)
def chart_theme():
    return {"config": {
        "font": "Inter, sans-serif",
        "view": {"stroke": None},
        "title": {"anchor": "start", "fontSize": 17, "fontWeight": 500, "subtitleFontSize": 13,
                  "subtitleColor": MUTED, "offset": 14},
        "axis": {"labelColor": MUTED, "titleColor": MUTED, "labelFontSize": 12, "titleFontSize": 12,
                 "domain": False, "ticks": False, "gridColor": "rgba(128,128,128,0.18)"},
        "legend": {"labelColor": MUTED, "orient": "top", "title": None, "labelFontSize": 12},
    }}


def headline(text, sub=None):
    st.markdown(f'<div class="headline">{text}</div>' + (f'<div class="sub">{sub}</div>' if sub else ""),
                unsafe_allow_html=True)


def chart_head(title, sub):
    st.markdown(f'<div class="headline" style="font-size:1.06rem;font-weight:500">{title}</div>'
                f'<div class="sub">{sub}</div>', unsafe_allow_html=True)


def tiles(items):
    """items: (label, value, note, highlighted)"""
    html = "".join(f'<div class="tile{" hot" if hot else ""}"><div class="k">{k}</div><div class="v">{v}</div>'
                   f'<div class="n">{n}</div></div>' for k, v, n, hot in items)
    st.markdown(f'<div class="tiles">{html}</div>', unsafe_allow_html=True)


def source(text):
    st.markdown(f'<div class="source">{text}</div>', unsafe_allow_html=True)


# ── scoring ───────────────────────────────────────────────────────────────────
@st.cache_resource(show_spinner="Loading the trained models…")
def service():
    return ScoringService(ART)


@st.cache_data(ttl=3600, show_spinner="Downloading IESO zonal demand…")
def ieso_history():
    return service().history("ieso")


def run(src: str, base: pd.DataFrame, new: pd.DataFrame | None = None):
    demand = service().add_hours(base, new) if new is not None and len(new) else base
    board, plan, probs = service().score(demand)
    return board, plan, probs, service().to_json(board, plan, probs, src)


# ── API-style request: ?format=json ───────────────────────────────────────────
qp = st.query_params
if qp.get("format") == "json":
    try:
        if qp.get("mode", "ieso") == "score":
            base = service().history("saved")
            values = {z: float(qp[z]) for z in ZONES if z in qp}
            new = service().hours_from_values(base, values, int(qp.get("hours", 1))) if values else None
            *_, result = run("your demand (query)", base, new)
        else:
            *_, result = run("IESO PUB_DemandZonal", ieso_history())
        st.json(result)
    except Exception as e:
        st.json({"error": str(e)})
    st.stop()


# ── live board ────────────────────────────────────────────────────────────────
def board_headline(board):
    by = {p: board.loc[board["priority"] == p, "zone"].tolist() for p in ["P1", "P2", "P3", "P4"]}
    names = lambda zs: ", ".join(zs[:-1]) + (" and " if len(zs) > 1 else "") + zs[-1]
    if by["P1"]:
        t = f"{names(by['P1'])} {'needs' if len(by['P1']) == 1 else 'need'} a crew now"
        if by["P2"]:
            t += f"; {names(by['P2'])} should prepare"
        return t
    if by["P2"]:
        return f"No zone needs a crew now; {names(by['P2'])} should prepare for an inspection"
    top = board.iloc[0]
    return f"All 10 zones are routine or monitor-only; {top['zone']} has the highest risk at {top['severity_prob']:.0%}"


@st.cache_data(ttl=3600, show_spinner="Writing the shift briefing…")
def cached_briefing(result_json: str) -> dict:
    return bf.generate_briefing(json.loads(result_json))


def shift_briefing(result):
    try:
        out = cached_briefing(json.dumps(result, sort_keys=True))
    except bf.BoardError as e:
        st.warning(f"Shift briefing refused: the board failed its checks ({e}).")
        return
    if out["source"] == "llm":
        badge = f"Written by an LLM ({out['model']}) and checked against the board"
    else:
        badge = f"Template briefing (LLM not used: {out['reasons'][0]})"
    st.markdown(f'<div class="headline" style="font-size:1.06rem;font-weight:500">Shift briefing</div>'
                f'<div class="sub">{badge} · a draft for the supervisor – the board below is the source of truth</div>',
                unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown(out["text"])
    if out["source"] == "template" and out.get("rejected_llm_text"):
        with st.expander("Why the LLM's draft was rejected"):
            st.markdown("\n".join(f"- {r}" for r in out["reasons"]))
            st.code(out["rejected_llm_text"], language=None)


RISK_BANDS = [  # (lower bound, label, RGB)
    (0.75, "Very high (≥ 75%)", (217, 58, 43)), (0.50, "High (50–75%)", (238, 125, 34)),
    (0.25, "Moderate (25–50%)", (242, 194, 48)), (0.00, "Low (< 25%)", (46, 158, 91))]


LABEL_POS = {  # (text anchor, pixel offset) – keeps the crowded southern labels apart
    "Northwest": ("middle", [0, -26]), "Northeast": ("middle", [0, -26]), "Ottawa": ("middle", [0, -26]),
    "East": ("start", [20, 6]), "Toronto": ("start", [20, -4]), "Niagara": ("start", [20, 16]),
    "Essa": ("middle", [0, -26]), "Bruce": ("end", [-20, 0]), "Southwest": ("middle", [0, 26]),
    "West": ("end", [-20, 0])}


def risk_band(p):
    return next(b for b in RISK_BANDS if p >= b[0])


def risk_map(board):
    d = board[["zone", "priority", "severity_prob", "expected_hrs"]].copy()
    d["lat"] = d["zone"].map(lambda z: dp.HUBS[z][0])
    d["lon"] = d["zone"].map(lambda z: dp.HUBS[z][1])
    d["band"] = d["severity_prob"].map(lambda p: risk_band(p)[1])
    d["color"] = d["severity_prob"].map(lambda p: [*risk_band(p)[2], 225])
    d["radius_m"] = 14000 + 26000 * d["severity_prob"]
    off = d["zone"].map(LABEL_POS)
    d["anchor"] = off.map(lambda o: o[0])
    d["offset"] = off.map(lambda o: o[1])
    d["risk"] = d["severity_prob"].map("{:.0%}".format)
    d["label"] = d["zone"] + " " + d["risk"]
    d["action"] = d["priority"].map(PR_NAME)
    d["stress_h"] = d["expected_hrs"].round(1)

    top = d.sort_values("severity_prob", ascending=False)
    hot = top[top["severity_prob"] >= 0.75]["zone"].tolist()
    chart_head(f"{len(hot)} of 10 zones are at very high risk" + (f": {', '.join(hot)}" if hot else ""),
               "Peak predicted stress probability in the next 24 h · one circle per zone at its hub city · "
               "circle size grows with risk")
    dots = pdk.Layer("ScatterplotLayer", d, get_position="[lon, lat]", get_fill_color="color",
                     get_radius="radius_m", radius_min_pixels=7, radius_max_pixels=20, stroked=True,
                     get_line_color=[255, 255, 255], line_width_min_pixels=2, pickable=True)
    labels = pdk.Layer("TextLayer", d, get_position="[lon, lat]", get_text="label", get_size=12,
                       get_color=[31, 31, 31], get_text_anchor="anchor", get_alignment_baseline="'center'",
                       get_pixel_offset="offset", font_weight=700, background=True,
                       get_background_color=[255, 255, 255, 225], background_padding=[4, 2])
    st.pydeck_chart(pdk.Deck(
        layers=[dots, labels], map_style="light",
        initial_view_state=pdk.ViewState(latitude=45.2, longitude=-82.3, zoom=5.5),
        tooltip={"html": "<b>{zone}</b><br/>Peak risk: {risk} ({band})<br/>"
                         "Priority: {priority} · {action}<br/>Expected stress: {stress_h} h",
                 "style": {"fontFamily": "Inter, sans-serif", "fontSize": "13px"}}),
        height=480, use_container_width=True)
    key = "".join(f'<span style="display:inline-flex;align-items:center;margin-right:18px">'
                  f'<span style="width:12px;height:12px;border-radius:50%;background:rgb{c};margin-right:6px">'
                  f'</span>{lbl}</span>' for _, lbl, c in RISK_BANDS)
    st.markdown(f'<div class="sub" style="margin-top:6px">{key}</div>', unsafe_allow_html=True)
    source("Hub cities from the routing layer (e.g. Northwest = Thunder Bay, Bruce = Kincardine); "
           "circles mark zones, not zone boundaries.")


def show_board(board, plan, probs, result):
    issued = result["issued"]
    headline(board_headline(board),
             f"Board issued {issued} · source: {result['source']} · next 24 h, 10 IESO transmission zones")
    n = board["priority"].value_counts()
    tiles([(f"{p} · {PR_NAME[p]}", int(n.get(p, 0)),
            ", ".join(board.loc[board["priority"] == p, "zone"]) or "–", p == "P1" and n.get(p, 0) > 0)
           for p in ["P1", "P2", "P3", "P4"]])

    shift_briefing(result)
    risk_map(board)

    left, right = st.columns([3, 2], gap="large")
    with left:
        d = board[["zone", "priority", "severity_prob", "expected_hrs"]].copy()
        d["label"] = d["severity_prob"].map("{:.0%}".format)
        d["plabel"] = d["priority"] + " " + d["priority"].map(PR_NAME)
        order = d.sort_values("severity_prob", ascending=False)["zone"].tolist()
        top = d.iloc[0]
        base = alt.Chart(d).encode(y=alt.Y("zone:N", sort=order, title=None, axis=alt.Axis(labelFontSize=13)))
        bars = base.mark_bar(height=22, cornerRadiusEnd=2).encode(
            x=alt.X("severity_prob:Q", title=None, axis=None, scale=alt.Scale(domain=[0, 1.08])),
            color=alt.Color("plabel:N", scale=alt.Scale(domain=[f"{p} {PR_NAME[p]}" for p in PR_COLOR],
                                                        range=list(PR_COLOR.values()))),
            tooltip=[alt.Tooltip("zone:N"), alt.Tooltip("priority:N"),
                     alt.Tooltip("severity_prob:Q", title="peak risk", format=".0%"),
                     alt.Tooltip("expected_hrs:Q", title="expected stress h", format=".1f")])
        text = base.mark_text(align="left", dx=6, fontWeight=600, fontSize=13).encode(
            x="severity_prob:Q", text="label:N")
        chart_head(f"{top['zone']} carries the highest stress risk in the next 24 h",
                   "Peak predicted stress probability per zone, coloured by priority")
        st.altair_chart((bars + text).properties(height=380), use_container_width=True)

    with right:
        chart_head("Where each zone sits on the priority matrix",
                   "Severity (peak risk) × persistence (expected stress hours)")
        cells = board.groupby(["severity", "persistence"])["zone"].apply(list).to_dict()
        rows = ""
        for sev in reversed(mp.SEV_LABELS):
            rows += f'<tr><th class="row">{sev}</th>'
            for j, per in enumerate(mp.PER_LABELS):
                p = mp.PRIORITY[sev][j]
                zs = cells.get((sev, per), [])
                bg = PR_COLOR[p] if zs else "transparent"
                fg = "#fff" if zs and p in ("P1",) else INK if zs else MUTED
                border = PR_COLOR[p] if not zs else bg
                rows += (f'<td style="background:{bg};border-color:{border};color:{fg}">'
                         f'<div class="p">{p}</div><div class="z">{"<br>".join(zs)}</div></td>')
            rows += "</tr>"
        head = "".join(f"<th>{p}</th>" for p in mp.PER_LABELS)
        st.markdown(f'<table class="matrix"><tr><th></th>{head}</tr>{rows}</table>', unsafe_allow_html=True)

    # 24 h outlook
    long = pd.concat([pd.DataFrame({"zone": z, "hours_ahead": range(1, len(v) + 1), "prob": list(v)})
                      for z, v in probs.items()], ignore_index=True)
    hot = board.loc[board["priority"].isin(["P1", "P2"]), "zone"].tolist() or [board.iloc[0]["zone"]]
    long["group"] = long["zone"].where(long["zone"].isin(hot), "Other zones")
    other = alt.Chart(long[long["group"] == "Other zones"]).mark_line(color=GREY, strokeWidth=1.5).encode(
        x=alt.X("hours_ahead:Q", title="Hours ahead", scale=alt.Scale(domain=[1, 24]),
                axis=alt.Axis(values=[1, 3, 6, 12, 18, 24], labelExpr="'T+' + datum.value")),
        y=alt.Y("prob:Q", title=None, axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1])),
        detail="zone:N", tooltip=["zone:N", "hours_ahead:Q", alt.Tooltip("prob:Q", format=".0%")])
    hl = alt.Chart(long[long["group"] != "Other zones"]).mark_line(color=BLUE, strokeWidth=3).encode(
        x="hours_ahead:Q", y="prob:Q", detail="zone:N",
        tooltip=["zone:N", "hours_ahead:Q", alt.Tooltip("prob:Q", format=".0%")])
    ends = long[(long["group"] != "Other zones") & (long["hours_ahead"] == long.groupby("zone")["hours_ahead"].transform("max"))]
    lbl = alt.Chart(ends).mark_text(align="left", dx=6, color=BLUE, fontWeight=600).encode(
        x="hours_ahead:Q", y="prob:Q", text="zone:N")
    peak_z = max(hot, key=lambda z: max(probs[z]))
    peak_h = int(pd.Series(list(probs[peak_z])).idxmax()) + 1
    chart_head(f"{peak_z} peaks at T+{peak_h}",
               f"Stress probability T+1 to T+24 · blue: {', '.join(hot)} · grey: the other zones")
    st.altair_chart((other + hl + lbl).properties(height=300), use_container_width=True)

    # crew plan
    headline("Crew and inspection plan",
             "Rule-based routing with the two-mode protocol · crew counts and zone-to-LDC map are assumed values")
    table = service().to_table(board, plan)
    show = table.rename(columns={"zone": "Zone", "priority": "Priority", "action": "Action",
                                 "demand_MW": "Demand (MW)", "peak_risk": "Peak risk",
                                 "expected_stress_h": "Stress h", "peak_hour": "Peak hour",
                                 "crew_mode": "Crew mode", "crew_status": "Crew", "inspection": "Inspection",
                                 "severity": "Severity", "persistence": "Persistence"})
    st.dataframe(show.style.format({"Demand (MW)": "{:,.0f}", "Peak risk": "{:.0%}", "Stress h": "{:.1f}",
                                    "Peak hour": lambda t: f"{t:%a %H:%M}"})
                 .apply(lambda r: [f"background-color:{BLUE};color:#fff" if r["Priority"] == "P1" else
                                   ("background-color:#DCE9F8;color:#1F1F1F" if r["Priority"] == "P2" else "")
                                   for _ in r], axis=1),
                 use_container_width=True, hide_index=True)
    c1, c2, _ = st.columns([1, 1, 3])
    stamp = issued.replace(" ", "_").replace(":", "")
    c1.download_button("Download CSV", table.to_csv(index=False), f"grid_stress_{stamp}.csv", "text/csv")
    c2.download_button("Download JSON", json.dumps(result, indent=2), f"grid_stress_{stamp}.json", "application/json")
    st.caption(f"Board derived from IESO zonal demand. {IESO_NOTICE}.")
    with st.expander("JSON response"):
        st.json(result)


# ── 2026 backtest (numbers from the Data Pipeline Report) ─────────────────────
KPIS = [  # KPI, target, final, status
    ("Data completeness", "≥ 99%", "99.998%", "Met"), ("Spike hours removed", "≤ 0.5%", "0.188%", "Met"),
    ("PR-AUC T+1", "≥ 0.80", "0.876", "Met"), ("PR-AUC T+24", "≥ 0.40", "0.493", "Met"),
    ("Lift over random T+24", "≥ 3×", "6.14×", "Met"), ("Recall T+6", "≥ 0.70", "0.757", "Met"),
    ("F1 T+6", "≥ 0.50", "0.463", "Near (recall trade-off)"),
    ("Skill vs persistence T+12", "≥ 2×", "3.55×", "Met"), ("P1 alert rate", "5–10%", "6.26%", "Met"),
    ("P1 precision", "≥ 60%", "89.2%", "Met"), ("Event recall (P1+P2)", "≥ 70%", "88.4%", "Met"),
    ("P1/P4 stress ratio", "≥ 10×", "24.0×", "Met"), ("P1 crew coverage", "≥ 100%", "100%", "Met"),
    ("Pre-position on-time", "≥ 80%", "87.0%", "Met"),
    ("Dispatch hit rate", "≥ 70%", "69.1%", "Near (more crews sent by escalations)"),
    ("Median warning time", "≥ 4 h", "21 h", "Met"), ("Crew utilization", "10–60%", "30.7%", "Met"),
    ("Stress rate drift (test / train)", "0.5–2.0", "0.96", "Met"), ("Escalations per day", "≤ 3", "2.9", "Met"),
    ("Events warned ≥ 3 h ahead", "≥ 80%", "82.1%", "Met"), ("Respond-now share", "≤ 50%", "29.3%", "Met"),
    ("Contractor escalations", "≤ 10", "0", "Met"),
]
SETUPS = [("06:00 board only", 44.7), ("4× board only", 73.6), ("4× + P1-only escalation", 73.6),
          ("4× + P1/P2 escalation, confirm 3 h", 75.0), ("4× + P1/P2 escalation, confirm 2 h", 77.0),
          ("New board every hour", 80.8)]
SURGE = [("P1", "Act now", 19.5, 21.9), ("P2", "Prepare", 19.9, 19.7),
         ("P3", "Monitor", 17.8, 15.5), ("P4", "Routine", 13.0, 13.8)]
F1 = [("T+1", 1, 0.80, 0.79), ("T+3", 3, 0.62, 0.54), ("T+6", 6, 0.53, 0.34),
      ("T+12", 12, 0.47, 0.24), ("T+24", 24, 0.51, 0.51)]  # persistence T+1/T+3/T+24 read off the report chart


def show_backtest():
    headline("The final operating setup meets 20 of 22 KPIs in the 2026 backtest",
             "Train ≤ 2024 · validate 2025 · test 1 Jan – 15 Nov 2026 · 4× daily board + confirmed P1/P2 escalations")
    tiles([("Event recall (P1+P2)", "88.4%", "target ≥ 70%", True), ("P1 precision", "89.2%", "target ≥ 60%", False),
           ("Median warning", "21 h", "target ≥ 4 h", False), ("Crew utilization", "30.7%", "target 10–60%", False)])

    a, b = st.columns(2, gap="large")
    with a:
        d = pd.DataFrame(SETUPS, columns=["setup", "pct"])
        d["chosen"] = d["setup"].eq("4× + P1/P2 escalation, confirm 2 h")
        base = alt.Chart(d).encode(y=alt.Y("setup:N", sort=None, title=None, axis=alt.Axis(labelLimit=260)))
        bars = base.mark_bar(height=24).encode(
            x=alt.X("pct:Q", axis=None, scale=alt.Scale(domain=[0, 88])),
            color=alt.condition("datum.chosen", alt.value(BLUE), alt.value(GREY)))
        txt = base.mark_text(align="right", dx=-6, fontWeight=700).encode(
            x="pct:Q", text=alt.Text("pct:Q", format=".1f"),
            color=alt.condition("datum.chosen", alt.value("#fff"), alt.value(INK)))
        rule = alt.Chart(pd.DataFrame({"x": [80]})).mark_rule(strokeDash=[4, 4], color=MUTED).encode(x="x:Q")
        chart_head("The chosen hybrid warns 77% of stress events ≥ 3 h ahead",
                   "795 stress events (≥ 3 h), 2026 · dashed line = 80% target")
        st.altair_chart((bars + txt + rule).properties(height=300), use_container_width=True)
        source("Report: Final operating setup · notebook cell H5")
    with b:
        d = pd.DataFrame([(p, f"{p} {n}", "Fixed thresholds (v2)", v2) for p, n, v2, _ in SURGE] +
                         [(p, f"{p} {n}", "Sliding thresholds (v3)", v3) for p, n, _, v3 in SURGE],
                         columns=["p", "priority", "version", "surge"])
        enc = dict(x=alt.X("priority:N", title=None, axis=alt.Axis(labelAngle=0, labelFontSize=13)),
                   xOffset="version:N", y=alt.Y("surge:Q", axis=None, scale=alt.Scale(domain=[0, 25])))
        bars = alt.Chart(d).mark_bar().encode(**enc, color=alt.Color(
            "version:N", scale=alt.Scale(range=[GREY, BLUE])))
        txt = alt.Chart(d).mark_text(dy=-8, fontSize=12).encode(**enc, text=alt.Text("surge:Q", format="+.1f"))
        chart_head("Only the sliding-threshold matrix ranks surges in strict order",
                   "Next-24 h peak vs previous week's average demand (%), 2026")
        st.altair_chart((bars + txt).properties(height=300), use_container_width=True)
        source("Report: Priority matrix (v1, v2, v3) · 3,100 zone-days")

    d = pd.DataFrame(F1, columns=["h", "hours", "Ensemble", "Persistence"])
    band = alt.Chart(d).mark_area(color=BLUE, opacity=0.12).encode(
        x=alt.X("hours:Q", title="Hours ahead", axis=alt.Axis(values=[1, 3, 6, 12, 24], labelExpr="'T+' + datum.value")),
        y=alt.Y("Ensemble:Q", title="F1", scale=alt.Scale(domain=[0, 1])), y2="Persistence:Q")
    ens = alt.Chart(d).mark_line(color=BLUE, strokeWidth=3, point=alt.OverlayMarkDef(color=BLUE, size=60)).encode(
        x="hours:Q", y="Ensemble:Q")
    per = alt.Chart(d).mark_line(color=GREY, strokeWidth=2.5, strokeDash=[6, 4],
                                 point=alt.OverlayMarkDef(color=GREY, size=50)).encode(x="hours:Q", y="Persistence:Q")
    lab = alt.Chart(d).mark_text(dy=-14, color=BLUE, fontSize=12).encode(
        x="hours:Q", y="Ensemble:Q", text=alt.Text("Ensemble:Q", format=".2f"))
    chart_head("The ensemble adds most over persistence at T+6 to T+12",
               "F1 on the 2026 test year, mean of 10 zones · blue: ensemble · grey dashed: persistence")
    st.altair_chart((band + per + ens + lab).properties(height=300), use_container_width=True)
    source("Report: Evaluation · notebook cell E1")

    headline("KPI scorecard", "Final operating setup · 20 met, 2 near")
    k = pd.DataFrame(KPIS, columns=["KPI", "Target", "Final", "Status"])
    st.dataframe(k.style.apply(lambda r: ["", "", "font-weight:600",
                                          f"color:{BLUE};font-weight:600" if r["Status"] == "Met"
                                          else "color:#B26B00;font-weight:600"], axis=1),
                 use_container_width=True, hide_index=True, height=35 * len(k) + 38)
    source("With the assumed 13 crews every P1 alert is covered; cutting to 3 crews drops P1 coverage to 22%.")


# IESO Terms of Use: this notice must accompany every reproduction of IESO content (docs/DATA_CARD.md).
IESO_NOTICE = ("Copyright © 2004-2026 Independent Electricity System Operator, all rights reserved. "
               "This information is subject to the Terms of Use set out in the IESO's website (www.ieso.ca)")

# ── page ──────────────────────────────────────────────────────────────────────
st.title("Grid Stress & Maintenance Dispatch Assistant")
st.markdown('<div class="byline">IESO zonal demand → 24-hour stress outlook → P1–P4 priority → crew plan · '
            'sliding-threshold XGBoost + CatBoost ensemble (depth 4), F2 alert thresholds</div>',
            unsafe_allow_html=True)

page = st.sidebar.radio("View", ["Today's board", "Score my demand", "2026 backtest"])
st.sidebar.caption("IESO publishes zonal demand once a day (about 08:00, up to the previous day). "
                   "For the current hour, send your own readings with **Score my demand**.")
st.divider()

if page == "Today's board":
    top = st.columns([4, 1])
    if top[1].button("Pull latest IESO data", use_container_width=True):
        ieso_history.clear()
    try:
        base = ieso_history()
        top[0].caption(f"IESO zonal demand available up to **{base.index.max():%a %d %b %Y, %H:00}**.")
        show_board(*run("IESO PUB_DemandZonal", base))
    except Exception as e:
        st.error(f"Couldn't download IESO data ({e}). Try **Pull latest IESO data** again in a minute, "
                 "or use **Score my demand → Saved history**.")

elif page == "Score my demand":
    headline("Score your own demand", "New hours are added right after the last real hour; "
                                      "the outlook is issued at the last new hour.")
    src = st.radio("Build on", ["Saved history", "Latest IESO history"], horizontal=True)
    try:
        base = ieso_history() if src.startswith("Latest") else service().history("saved")
    except Exception as e:
        st.warning(f"IESO download failed ({e}); using the saved history.")
        base = service().history("saved")
    st.caption(f"Last real hour: **{base.index.max():%a %d %b %Y, %H:00}**.")

    tab_form, tab_file = st.tabs(["Type MW per zone", "Upload CSV / JSON"])
    with tab_form:
        hours = st.number_input("Hold these values for how many hours?", 1, 24, 1)
        ed = st.data_editor(pd.DataFrame({"zone": ZONES, "latest_MW": base[ZONES].iloc[-1].round(0).values,
                                          "your_MW": base[ZONES].iloc[-1].round(0).values}),
                            hide_index=True, use_container_width=True, disabled=["zone", "latest_MW"],
                            column_config={"your_MW": st.column_config.NumberColumn("Your MW", min_value=0.0,
                                                                                      step=10.0, format="%.0f")})
        form_new = service().hours_from_values(base, dict(zip(ed["zone"], ed["your_MW"])), hours)
    with tab_file:
        st.markdown("CSV: a `Datetime` column plus one column per zone (hourly rows).  \n"
                    "JSON: `{\"Toronto\": 7041, ...}` for one new hour, or a list of rows with `Datetime`.")
        up = st.file_uploader("Demand file", type=["csv", "json"])
        file_new = None
        if up is not None:
            try:
                file_new = service().parse_upload(up.name, up.getvalue())
                if not isinstance(file_new.index, pd.DatetimeIndex):
                    file_new = service().hours_from_values(base, file_new.iloc[0].to_dict(), 1)
                st.dataframe(file_new, use_container_width=True)
            except Exception as e:
                st.error(f"Couldn't read the file ({e}).")
    use_file = file_new is not None and st.toggle("Use the uploaded file instead of the typed values", value=True)
    if st.button("Score", type="primary"):
        new = file_new if use_file else form_new
        st.session_state["scored"] = run("your demand (file)" if use_file else "your demand (typed)", base, new)
    if "scored" in st.session_state:
        st.divider()
        show_board(*st.session_state["scored"])

else:
    show_backtest()

st.divider()
st.caption(f"Data: IESO public report PUB_DemandZonal. {IESO_NOTICE}. "
           "IESO does not endorse this app; crew numbers and hub cities are assumptions, not IESO data.")

with st.sidebar.expander("Use it like an API"):
    st.markdown("Add to the page address to get only the JSON:\n"
                "* `?mode=ieso&format=json`\n"
                "* `?mode=score&Toronto=7041&hours=1&format=json`\n\n"
                "Or call the REST API with an `X-API-Key` header.")
