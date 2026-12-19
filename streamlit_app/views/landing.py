import numpy as np
import plotly.graph_objects as go
import streamlit as st
from ui import hero, kit
from utils import charts, data, style
from ui.icons import svg


def render():
    df, k = data.employees(), data.kpis()
    mc, sc, fa = data.csv("monte_carlo.csv", index_col=0), data.csv("strategy_comparison.csv", index_col=0), data.csv("fairness_audit.csv")
    mcomp, plan = data.csv("model_comparison.csv", index_col=0), data.csv("retention_plan.csv")
    n, left = len(df), int(df.Attrition_flag.sum())
    rate = left / n
    auc = float(mcomp.loc["Logistic regression", "roc_auc"])
    pwin = float(mc.iloc[0, -1])
    s = df.sort_values("risk", ascending=False)
    top20 = s.Attrition_flag.iloc[: int(n * .2)].sum() / left
    ot = df.groupby("OverTime").Attrition_flag.mean()
    asm = data.assumptions()
    cost_attr = float((asm["replacement_cost_pct_of_annual_salary"] * 12 * df.loc[df.Attrition_flag == 1, "MonthlyIncome"]).sum())

    hero.hero(n, left, asm["budget"], k["net savings ($)"], k["ROI"], funded=int(k["employees supported"]))
    c1, c2, _ = st.columns([1.1, 1.1, 2.4])
    with c1:
        st.page_link("views/eda_who_leaves.py", label="Start the story", icon=":material/play_arrow:", width="stretch")
    with c2:
        st.page_link("views/optimizer_lab.py", label="Open the optimizer", icon=":material/calculate:", width="stretch")

    hero.countup([
        dict(v=n, l="employees analysed", c="#4d97ff", i="👥"),
        dict(v=left, l=f"left the company ({rate:.1%})", c="#ff7a45", i="🚪"),
        dict(v=round(auc, 2), d=2, l="model ROC-AUC (cross-validated)", c="#8b7cf6", i="🎯"),
        dict(v=round(k["net savings ($)"] / 1000), pre="$", suf="K", l="expected net savings from the optimal plan", c="#19d3b0", i="💰"),
        dict(v=round(k["ROI"], 2), d=2, suf="x", l="return on every retention dollar", c="#ffc857", i="📈"),
        dict(v=round(pwin * 100), suf="%", l="of 2,000 simulated worlds the plan makes money", c="#4d97ff", i="🛡️"),
    ], height=215)

    kit.section("Why this matters", "Attrition is expensive, concentrated and, to a large extent, predictable.", "alert")
    a, b = st.columns([3, 2], gap="large")
    with a:
        v = sc["net savings ($)"].sort_values()
        colors = [charts.AQUA if "MILP" in i else (charts.CORAL if x < 0 else "#4a628f") for i, x in v.items()]
        fig = go.Figure(go.Bar(x=v.values, y=v.index, orientation="h", marker_color=colors, text=[charts.usd(x, True) for x in v.values], textposition="outside", cliponaxis=False))
        fig.add_vline(x=0, line_color="#e8eefc", opacity=.5)
        fig.update_xaxes(tickprefix="$", range=[v.min() * 1.7, v.max() * 1.25])
        st.plotly_chart(charts.finish(fig, 430, "Same $150K, seven ways to spend it", "Expected net savings by strategy: the optimizer wins, a blanket raise loses money"), width="stretch")
    with b:
        kit.card("What attrition costs", f"<b>{left} people</b> left. At a replacement cost of {asm['replacement_cost_pct_of_annual_salary']:.0%} of annual salary, "
                 f"that is about <b>{charts.usd(cost_attr, True)}</b> a year, while the retention budget is only <b>{charts.usd(asm['budget'], True)}</b>.", "dollar", "coral",
                 "Replacement cost is an assumption, not observed data.")
        st.write("")
        kit.card("Where it concentrates", f"Employees who work <b>overtime</b> leave at <b>{ot['Yes']:.1%}</b> versus <b>{ot['No']:.1%}</b> for the rest. "
                 f"The risk model finds <b>{top20:.0%}</b> of all leavers in its riskiest 20% of employees.", "target", "blue")

    kit.section("The journey", "Six steps from raw data to a funded plan. Each box opens its page.", "route")
    q1 = fa[(fa.SelectedEmployees == 0)]
    steps = [
        ("01 · See who leaves", "search", "blue", f"Overtime workers leave at {ot['Yes'] / ot['No']:.1f}x the rate of the rest.", "views/eda_who_leaves.py"),
        ("02 · Score the risk", "activity", "violet", f"Calibrated logistic model, AUC {auc:.2f}: who is likely to leave, and how sure are we.", "views/risk_engine.py"),
        ("03 · Try a profile", "zap", "blue", "Build any employee and watch the model score it, explain it and price each action.", "views/risk_simulator.py"),
        ("04 · Optimize", "calc", "aqua", f"{k['employees supported']:.0f} people supported, {charts.usd(k['net savings ($)'], True)} net, solved to proven optimality.", "views/optimizer_lab.py"),
        ("05 · Stress-test", "flask", "amber", f"Profitable in {pwin:.0%} of 2,000 simulated worlds.", "views/scenarios.py"),
        ("06 · Check fairness", "scale", "coral", f"{len(q1)} groups get nothing from the pure-savings plan. We price the fix.", "views/fairness.py"),
    ]
    for row in (steps[:3], steps[3:]):
        cols = st.columns(3, gap="medium")
        for col, (t, ic, tone, body, page) in zip(cols, row):
            with col:
                kit.card(t, body, ic, tone)
                st.page_link(page, label="Open", icon=":material/arrow_forward:", width="stretch")
        st.write("")

    kit.section("What we found", None, "star")
    kit.insight(f"Attrition is <b>{rate:.1%}</b> overall but <b>{ot['Yes']:.1%}</b> among overtime workers. Overtime relief is the cheapest, highest-return action, so the plan spends "
                f"<b>{(plan.action == 'Overtime relief').mean():.0%}</b> of its slots on it.", "blue", "search", "Finding 1")
    kit.insight(f"Spending the same money on the right people beats every simple rule: <b>{charts.usd(sc.loc['Optimized (MILP)', 'net savings ($)'], True)}</b> net, against "
                f"<b>{charts.usd(sc.loc['Blanket raise', 'net savings ($)'], True)}</b> for a blanket raise.", "aqua", "trend", "Finding 2")
    zero = " and ".join(kit.group_label(a, b) for a, b in zip(q1.Attribute, q1.Group))
    kit.insight(f"A pure-savings plan gives nothing to <b>{zero}</b> because low salaries make them cheap to replace. This is a leadership trade-off, and the Fairness page prices it.", "coral", "scale", "Finding 3")
    kit.footer()


render()
