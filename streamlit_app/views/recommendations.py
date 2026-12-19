import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from ui import kit
from ui.icons import svg
from utils import charts, data, optimizer as opt, state
from utils.style import md

ACOL = {"Overtime relief": charts.CORAL, "Salary raise (+10%)": charts.VIOLET, "Training (+2 sessions)": charts.AMBER, "Stock option (+1 level)": charts.BLUE, "Flexible work (+1 WLB)": charts.AQUA}


def render():
    kit.header("STEP 08 · ACT", "clipboard", "Action plan",
               "What HR should do, who it should do it for, what it costs, what it returns, and what we still do not know. The numbers follow the assumptions in the sidebar.", "Recommendations")
    kit.assumption_bar()
    A = state.A(); plan, k, meta = state.current()
    S = opt.strategies(A["budget"], A["repl"], A["eff"], A["cmult"])
    if plan.empty:
        st.info("No action pays for itself under these assumptions."); st.stop()
    kit.kpis([
        dict(label="Expected net savings", value=charts.usd(k["net"]), icon="dollar", tone="aqua", hint=f"gross {charts.usd(k['gross'], True)} − cost {charts.usd(k['cost'], True)}"),
        dict(label="ROI", value=f"{k['roi']:.2f}x", icon="trend", tone="blue"),
        dict(label="Employees supported", value=f"{k['supported']}", icon="users", tone="violet"),
        dict(label="Leavers prevented (expected)", value=f"{k['prevented']:.1f}", icon="exit", tone="coral"),
        dict(label="vs a blanket raise", value=charts.usd(k["net"] - S.loc["Blanket raise", "net"], True), icon="award", tone="amber", hint=f"the blanket raise would net {charts.usd(S.loc['Blanket raise', 'net'], True)}"),
    ])

    by_act = plan.groupby("action").agg(n=("cost", "size"), cost=("cost", "sum"), net=("net_gain", "sum"), risk=("risk", "mean")).sort_values("n", ascending=False)
    by_dep = plan.groupby("Department").agg(n=("cost", "size"), cost=("cost", "sum"), net=("net_gain", "sum"))
    top_act = by_act.index[0]; top_dep = by_dep.n.idxmax()
    kit.section("Do this", "A four-step rollout built from the plan.", "rocket")
    c1, c2 = st.columns(2, gap="large")
    with c1:
        kit.card("1 · Fund the targeted plan", f"Approve <b>{charts.usd(k['cost'])}</b> for <b>{k['supported']}</b> named employees, not a blanket raise. Expected net savings <b>{charts.usd(k['net'], True)}</b>.", "check", "aqua")
    with c2:
        kit.card(f"2 · Start with {top_act.lower()}", f"<b>{int(by_act.n.iloc[0])}</b> of the {k['supported']} slots. The plan's largest group is <b>{top_dep}</b> ({int(by_dep.n.max())} people in total). Cheap, fast and aimed at the strongest driver of attrition.", "zap", "coral")
    st.write("")
    c3, c4 = st.columns(2, gap="large")
    with c3:
        kit.card("3 · Pilot before scaling", f"Hold back a <b>control group</b> of similar high-risk employees and measure what each action really changes. Effectiveness is the largest unknown in the model (assumed {A['eff']:.0%}).", "flask", "amber")
    with c4:
        kit.card("4 · Re-run every quarter", "Refresh the scores and the plan with new data. Employees who leave, get promoted or change role change who the best use of money is.", "clock", "violet")

    md(f"""<div class="road"><div><span>Days 0–30</span><b>Approve & communicate</b></div><div><span>Days 30–90</span><b>Launch {top_act.lower()}, set up control group</b></div>
    <div><span>Days 90–180</span><b>Measure retention by action</b></div><div><span>Day 180+</span><b>Re-fit, re-plan, scale what works</b></div></div>""")

    kit.section("What the plan looks like", None, "pie")
    a, b = st.columns(2, gap="large")
    g = plan.groupby(["Department", "action"]).agg(cost=("cost", "sum"), n=("cost", "size")).reset_index()
    fig = px.bar(g, x="Department", y="cost", color="action", color_discrete_map=ACOL, text="n")
    fig.update_traces(texttemplate="%{text} people", textposition="inside"); fig.update_yaxes(tickformat="$~s", title="spend"); fig.update_layout(legend_title=None, legend=dict(orientation="h", x=0, xanchor="left", y=-0.2, yanchor="top"))
    a.plotly_chart(charts.finish(fig, 400, "Spend by department and action"), width="stretch")
    ba = by_act.reset_index()
    fig = go.Figure(go.Bar(x=ba.net, y=ba.action, orientation="h", marker_color=[ACOL[x] for x in ba.action], text=[f"{charts.usd(v, True)} · {n} people" for v, n in zip(ba.net, ba.n)], textposition="outside", cliponaxis=False))
    fig.update_xaxes(tickformat="$~s", range=[0, ba.net.max() * 1.75]); fig["layout"]["yaxis"]["autorange"] = "reversed"
    b.plotly_chart(charts.finish(fig, 400, "Net gain by action"), width="stretch")
    t = by_act.assign(avg_risk=by_act.risk).drop(columns="risk").rename(columns=dict(n="employees", cost="cost ($)", net="net gain ($)", avg_risk="average risk")).round(2)
    st.dataframe(t, width="stretch", column_config={"average risk": st.column_config.ProgressColumn("average risk", min_value=0, max_value=1, format="percent"), "cost ($)": st.column_config.NumberColumn(format="$%d"), "net gain ($)": st.column_config.NumberColumn(format="$%d")})

    kit.section("Decide this", "Leadership choices the model cannot make.", "scale")
    base_k = opt.solve(**{**state.solve_args(), "reserve": 0.0})[1]
    p20, k20, m20 = opt.solve(**{**state.solve_args(), "reserve": 0.20})
    d1, d2 = st.columns(2, gap="large")
    with d1:
        eq = f"Reserving 20% of the budget for the lowest-income quintile would support <b>{int((p20.IncomeBand == 'Q1 lowest').sum())}</b> of them and cost <b>{charts.usd(base_k['net'] - k20['net'])}</b> ({(base_k['net'] - k20['net']) / base_k['net']:.1%}) of net savings." if m20["status"] != "Infeasible" else "A 20% reserve is not feasible with these rules."
        kit.card("How much savings to trade for equity?", "A pure-savings plan gives nothing to employees aged 18–25 or the lowest-income quintile, because low salaries make them cheap to replace. " + eq, "scale", "violet", "Priced live on the Fairness page.")
    with d2:
        kit.card("How big should the budget be?", f"Returns flatten as spending grows. At your assumptions, doubling the budget to <b>{charts.usd(A['budget'] * 2, True)}</b> raises net savings to <b>{charts.usd(opt.solve(**{**state.solve_args(), 'budget': A['budget'] * 2})[1]['net'], True)}</b>, "
                 f"but each extra dollar earns less than the first.", "wallet", "blue", "See the budget curve on the Scenarios page.")

    kit.section("Take it with you", None, "download")
    summary = f"""# Retention plan summary

Budget: {charts.usd(A['budget'])} | Replacement cost: {A['repl']:.0%} of salary | Effectiveness: {A['eff']:.0%} | Action cost multiplier: {A['cmult']:.2f}

- Employees supported: {k['supported']}
- Programme cost: {charts.usd(k['cost'])}
- Expected leavers prevented: {k['prevented']:.1f}
- Expected net savings: {charts.usd(k['net'])} (ROI {k['roi']:.2f}x)
- Solver: {meta['status']}, gap to upper bound {meta['gap']:.3%}

## By action
""" + "\n".join(f"- {a}: {int(r.n)} people, cost {charts.usd(r.cost)}, net gain {charts.usd(r.net)}" for a, r in by_act.iterrows()) + """

## Caveats
Replacement cost, effectiveness and action costs are assumptions. The dataset is synthetic IBM data. What-if risk drops come from a correlational model, not an experiment.
"""
    d1, d2, d3 = st.columns(3)
    d1.download_button("Plan (CSV)", plan.drop(columns=["idx"]).to_csv(index=False), "retention_plan.csv", "text/csv", icon=":material/download:", width="stretch")
    d2.download_button("Executive summary (Markdown)", summary, "retention_summary.md", "text/markdown", icon=":material/description:", width="stretch")
    d3.download_button("Full employee scores (CSV)", data.employees().to_csv(index=False), "employees_scored.csv", "text/csv", icon=":material/table:", width="stretch")

    kit.section("Limitations and what we still do not know", None, "info")
    l1, l2 = st.columns(2, gap="large")
    with l1:
        kit.card("What the numbers rest on", "<ul><li>The dataset is <b>synthetic IBM data</b>, so real-world results will differ.</li><li>Replacement cost (50% of salary), action effectiveness (50%) and action costs are <b>assumptions</b>.</li>"
                 "<li>What-if risk drops come from a <b>correlational</b> model, not an experiment.</li></ul>", "alert", "amber")
    with l2:
        kit.card("Data that would sharpen it", "<ul><li>Exit reasons and exit interviews.</li><li>Manager changes and team-level effects.</li><li>Performance trends over time (ratings only take values 3 and 4).</li><li>Market pay benchmarks, and the true cost of each action.</li></ul>", "database", "violet")
    kit.footer()


render()
