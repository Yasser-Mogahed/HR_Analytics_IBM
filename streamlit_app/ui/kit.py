"""Reusable page building blocks (all HTML is flattened by utils.style.md)."""
import streamlit as st
from html import escape
from ui.icons import svg
from utils.style import md, H

STEPS = {"landing": "Start", "data-trust": "Understand", "who-leaves": "Understand", "risk-engine": "Predict", "risk-simulator": "Predict",
         "optimizer-lab": "Decide", "scenarios": "Decide", "fairness": "Decide", "employee-lookup": "Act", "action-plan": "Act"}


def header(step, icon, title, sub, tag=None):
    md(f"""<div class="ph"><div class="ph-top"><span class="step">{escape(step)}</span><span class="eyebrow">{svg(icon, 16)} {escape(tag or '')}</span></div>
    <h1>{title}</h1><p>{sub}</p></div>""")


def section(title, caption=None, icon=None):
    ic = f'<span class="sec-ic">{svg(icon, 18)}</span>' if icon else ""
    md(f'<div class="sec">{ic}<div><h3>{title}</h3>' + (f"<p>{caption}</p>" if caption else "") + "</div></div>")


def kpis(items, cols=None):
    """items: dict(label, value, icon, tone in blue|coral|aqua|violet|amber, delta=None, delta_tone=None, hint=None)."""
    cells = []
    for n, it in enumerate(items):
        tone = it.get("tone", "blue")
        delta = ""
        if it.get("delta"):
            delta = f'<div class="kpi-d {it.get("delta_tone", "flat")}">{it["delta"]}</div>'
        hint = f'<div class="kpi-h">{it["hint"]}</div>' if it.get("hint") else ""
        import re
        long_ = " long" if len(re.sub(r"<[^>]+>", "", str(it["value"]))) > 9 else ""
        cells.append(f"""<div class="kpi t-{tone}{long_}" style="--i:{n}"><div class="kpi-ic">{svg(it.get("icon", "chart"), 20)}</div>
        <div class="kpi-v">{it["value"]}</div><div class="kpi-l">{it["label"]}</div>{delta}{hint}</div>""")
    md(f'<div class="kpis" style="--cols:{cols or len(items)}">' + "".join(cells) + "</div>")


def insight(text, tone="blue", icon="bulb", title="So what"):
    md(f'<div class="insight t-{tone}"><div class="insight-ic">{svg(icon, 20)}</div><div><b>{title}</b><span>{text}</span></div></div>')


def card(title, body, icon="info", tone="blue", foot=None):
    f = f'<div class="card-f">{foot}</div>' if foot else ""
    md(f'<div class="gcard t-{tone}"><div class="gcard-ic">{svg(icon, 22)}</div><h4>{title}</h4><div class="gcard-b">{body}</div>{f}</div>')


def group_label(attr, group):
    if attr == "AgeBand": return f"employees aged {group}"
    if attr == "IncomeBand": return "the lowest-income quintile" if "Q1" in str(group) else f"income band {group}"
    return f"{attr} {group}"


def chip(text, tone="blue"):
    return f'<span class="chip t-{tone}">{text}</span>'


def chips(items):
    md('<div class="chips">' + "".join(items) + "</div>")


def assumption_bar():
    """Read-only summary of the shared assumptions + link to the control room."""
    from utils import state
    a = state.A()
    base = state.is_base(a)
    parts = [chip(f"Budget ${a['budget']:,.0f}", "blue"), chip(f"Replacement cost {a['repl']:.0%} of salary", "violet"), chip(f"Effectiveness {a['eff']:.0%}", "violet"),
             chip(f"Action costs ×{a['cmult']:.2f}", "violet")]
    if a["allowed"] is not None: parts.append(chip(f"{len(a['allowed'])} action types allowed", "amber"))
    if a["dept_cap"]: parts.append(chip("Department cap on", "amber"))
    if a["reserve"] > 0: parts.append(chip(f"{a['reserve']:.0%} reserved for lowest-income quintile", "amber"))
    if a["floor"] > 0: parts.append(chip(f"Replacement floor ${a['floor']:,.0f}", "amber"))
    parts.append(chip("Notebook base case", "aqua") if base else chip("Custom assumptions", "coral"))
    md('<div class="abar"><span class="abar-t">' + svg("sliders", 16) + " Assumptions in use</span>" + "".join(parts) + '<span class="abar-h">Change them in the sidebar</span></div>')


def next_step(page, label, text, icon="arrow"):
    md(f'<div class="next"><div><span>Next in the story</span><b>{text}</b></div></div>')
    st.page_link(page, label=label, icon=":material/arrow_forward:", width="stretch")


def footer():
    md("""<div class="foot"><div><b>HR Analytics · Retention Optimizer</b> — BUA 305 Prescriptive Analytics · Yasser Mogahed ·
    <a href="https://github.com/Yasser-Mogahed/HR_Analytics_IBM" target="_blank">github.com/Yasser-Mogahed/HR_Analytics_IBM</a></div>
    <div>IBM HR Analytics attrition data (synthetic). Replacement cost, action effectiveness and action costs are <b>assumptions</b>, not observed facts.</div></div>""")
