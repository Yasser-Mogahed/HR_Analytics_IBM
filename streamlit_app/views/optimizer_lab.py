import numpy as np
import plotly.graph_objects as go
import streamlit as st
from ui import kit
from utils import charts, data, optimizer as opt, state

ACOL = {"Overtime relief": charts.CORAL, "Salary raise (+10%)": charts.VIOLET, "Training (+2 sessions)": charts.AMBER, "Stock option (+1 level)": charts.BLUE, "Flexible work (+1 WLB)": charts.AQUA}
RGBA = {charts.CORAL: "255,122,69", charts.VIOLET: "139,124,246", charts.AMBER: "255,200,87", charts.BLUE: "77,151,255", charts.AQUA: "25,211,176"}


def delta(now, base, fmt, higher_good=True):
    d = now - base
    if abs(d) < 1e-9:
        return None, None
    good = (d > 0) == higher_good
    return f"{'▲' if d > 0 else '▼'} {fmt(abs(d))} vs base case", "up" if good else "down"


def render():
    kit.header("STEP 04 · DECIDE", "calc", "Optimizer lab",
               "A budget-constrained integer program (PuLP + CBC) picks at most one action per employee to maximise expected net savings. Change the assumptions in the sidebar and the model re-plans instantly.", "Prescriptive model")
    kit.assumption_bar()
    A = state.A()
    with st.spinner("Solving the assignment problem..."):
        plan, k, meta = state.current()
    _, kb, _ = opt.solve()
    if meta["status"] == "Infeasible":
        st.error("These policy rules cannot all be met with this budget (for example, the reserve for the lowest-income quintile is larger than what can be spent there). Relax a rule in the sidebar."); st.stop()
    d1 = delta(k["net"], kb["net"], lambda v: charts.usd(v, True))
    d2 = delta(k["roi"], kb["roi"], lambda v: f"{v:.2f}x")
    kit.kpis([
        dict(label="Expected net savings", value=charts.usd(k["net"]), icon="dollar", tone="aqua", delta=d1[0], delta_tone=d1[1]),
        dict(label="Return on spend (ROI)", value=f"{k['roi']:.2f}x", icon="trend", tone="blue", delta=d2[0], delta_tone=d2[1]),
        dict(label="Employees supported", value=f"{k['supported']}", icon="users", tone="violet", hint=f"{k['supported'] / len(data.employees()):.1%} of the workforce"),
        dict(label="Leavers prevented (expected)", value=f"{k['prevented']:.1f}", icon="exit", tone="coral"),
        dict(label="Cost per leaver retained", value=charts.usd(k["per_retained"]) if k["prevented"] else "–", icon="wallet", tone="amber", hint=f"{k['budget_used']:.0%} of budget used"),
        dict(label="Riskiest 20% reached", value=f"{k['coverage']:.0%}", icon="target", tone="blue", hint="of the high-risk group"),
    ])
    gap = meta["gap"]
    kit.chips([kit.chip(f"Solver status: {meta['status']}", "aqua" if meta["status"] == "Optimal" else "amber"),
               kit.chip(f"Gap to the LP upper bound: {gap:.3%}" if meta["bound"] > 0 else "No profitable action", "aqua" if gap < .005 else "amber"),
               kit.chip(f"Objective {charts.usd(meta['objective'])}", "blue"), kit.chip("Assumption-driven: budget, replacement cost, effectiveness, action costs", "amber")])
    if plan.empty:
        st.info("No action pays for itself under these assumptions. Raise effectiveness or replacement cost, or lower action costs.")
        st.stop()

    kit.section("Where the money goes", "Budget → action → department.", "wallet")
    g = plan.groupby(["Department", "action"]).cost.sum().reset_index()
    acts, deps = list(plan.groupby("action").cost.sum().sort_values(ascending=False).index), sorted(plan.Department.unique())
    labels = ["Budget"] + acts + deps
    src = [0] * len(acts) + [1 + acts.index(r.action) for r in g.itertuples()]
    tgt = [1 + i for i in range(len(acts))] + [1 + len(acts) + deps.index(r.Department) for r in g.itertuples()]
    val = [plan[plan.action == x].cost.sum() for x in acts] + g.cost.tolist()
    lc = [f"rgba({RGBA[ACOL[a]]},.35)" for a in acts] + [f"rgba({RGBA[ACOL[r.action]]},.28)" for r in g.itertuples()]
    sk = go.Figure(go.Sankey(node=dict(label=labels, color=[charts.DEEP] + [ACOL[a] for a in acts] + [charts.SKY] * len(deps), pad=22, thickness=18, line=dict(width=0)),
                             link=dict(source=src, target=tgt, value=val, color=lc)))
    a, b = st.columns([3, 2], gap="large")
    a.plotly_chart(charts.finish(sk, 420, "Budget flow", f"{charts.usd(k['cost'])} across {k['supported']} employees"), width="stretch")
    byact = plan.groupby("action").agg(n=("cost", "size"), spend=("cost", "sum"), net=("net_gain", "sum")).reindex(acts)
    b.plotly_chart(charts.donut(byact.index.tolist(), byact.n.tolist(), [ACOL[x] for x in byact.index], f"{k['supported']}<br><span style='font-size:12px;color:#8a9bb8'>people</span>", 420, "Who gets which action"), width="stretch")
    top = byact.n.idxmax()
    kit.insight(f"<b>{top}</b> takes <b>{byact.n.max() / k['supported']:.0%}</b> of the slots: it is cheap and removes the biggest single driver of attrition. "
                f"The cheapest dollars first: the plan's lowest-return action still earns <b>{plan.return_per_dollar.min():.1f}x</b>.", "aqua", "target", "Reading")

    kit.section("Is this the best use of the money?", "The optimizer is compared with six simpler rules, all given the same budget and economics.", "award")
    S = opt.strategies(A["budget"], A["repl"], A["eff"], A["cmult"])
    v = S["net"].sort_values()
    fig = go.Figure(go.Bar(x=v.values, y=v.index, orientation="h", marker_color=[charts.AQUA if "MILP" in i else (charts.CORAL if x < 0 else "#4a628f") for i, x in v.items()],
                           text=[charts.usd(x, True) for x in v.values], textposition="outside", cliponaxis=False))
    fig.add_vline(x=0, line_color="#e8eefc", opacity=.5); fig.update_xaxes(tickprefix="$", range=[min(v.min() * 1.7, -1), v.max() * 1.25])
    Sr = S[["supported", "net", "roi", "prevented"]].rename(columns=dict(supported="people", net="net ($)", roi="ROI", prevented="prevented"))
    c, d = st.columns([3, 2], gap="large")
    c.plotly_chart(charts.finish(fig, 420, "Strategy race", "random rules are averages of 100 draws"), width="stretch")
    with d:
        st.dataframe(Sr.round(2), width="stretch", column_config={"net ($)": st.column_config.NumberColumn(format="$%d"), "people": st.column_config.NumberColumn(format="%d"), "ROI": st.column_config.NumberColumn(format="%.2fx"), "prevented": st.column_config.NumberColumn(format="%.1f")})
        kit.insight(f"Blanket raises and random targeting <b>lose money</b>. Greedy ranking comes close, but the integer program finds <b>{charts.usd(S.loc['Optimized (MILP)', 'net'] - S.loc['Greedy by return', 'net'], True)}</b> more by packing the budget exactly.", "coral", "alert", "Lesson")

    kit.section("The return curve", "Every employee's best action, sorted by return per dollar. The first dollars buy the most.", "trend")
    M = opt.mats(); V, C, G = opt.economics(A["repl"], A["eff"], A["cmult"], A["floor"])
    Gm = np.where(M["E"] & (M["D"] > 0), G, -np.inf)
    kbest = Gm.argmax(axis=1); gbest = Gm[np.arange(M["N"]), kbest]; cbest = C[np.arange(M["N"]), kbest]
    ok = gbest > 0
    o = np.argsort(-(gbest[ok] / cbest[ok]))
    cc, gg = np.cumsum(cbest[ok][o]), np.cumsum(gbest[ok][o])
    fig = go.Figure([go.Scatter(x=np.r_[0, cc], y=np.r_[0, gg], mode="lines", line=dict(color=charts.AQUA, width=3, shape="spline"), fill="tozeroy", fillcolor="rgba(25,211,176,.10)", name="net savings"),
                     go.Scatter(x=[k["cost"]], y=[k["net"]], mode="markers", marker=dict(size=16, color=charts.CORAL, line=dict(color="#fff", width=2)), name="your plan")])
    fig.add_vline(x=A["budget"], line_dash="dot", line_color=charts.CORAL, annotation_text=f"budget {charts.usd(A['budget'], True)}")
    fig.update_xaxes(title="cumulative spend ($)", tickprefix="$"); fig.update_yaxes(title="cumulative net savings ($)", tickprefix="$")
    e, f = st.columns([3, 2], gap="large")
    e.plotly_chart(charts.finish(fig, 400, "Diminishing returns", "the curve flattens once only low-return employees remain"), width="stretch")
    hist = go.Figure()
    hist.add_histogram(x=M["risk"], name="all employees", marker_color="#34507f", xbins=dict(start=0, end=1, size=.04), opacity=.9, histnorm="percent")
    hist.add_histogram(x=plan.risk, name="supported by the plan", marker_color=charts.AQUA, xbins=dict(start=0, end=1, size=.04), opacity=.75, histnorm="percent")
    hist.update_layout(barmode="overlay"); hist.update_xaxes(title="predicted risk of leaving", tickformat=".0%"); hist.update_yaxes(title="% of group")
    f.plotly_chart(charts.finish(hist, 400, "Whom does it pick?", f"average risk of the supported: {plan.risk.mean():.0%} vs {M['risk'].mean():.0%} overall"), width="stretch")

    kit.section("Who is in the plan", "Each dot is an employee. Risk alone does not decide: pay changes what a retained person is worth.", "users")
    df = M["df"]
    sc = go.Figure()
    rest = df[~df.EmployeeNumber.isin(plan.EmployeeNumber)]
    sc.add_trace(go.Scattergl(x=rest.risk, y=rest.MonthlyIncome, mode="markers", name="not supported", marker=dict(color="#34507f", size=5, opacity=.55), hovertemplate="risk %{x:.0%}<br>income $%{y:,.0f}<extra></extra>"))
    for a_ in acts:
        p_ = plan[plan.action == a_]
        inc = df.set_index("EmployeeNumber").loc[p_.EmployeeNumber, "MonthlyIncome"].values
        sc.add_trace(go.Scatter(x=p_.risk, y=inc, mode="markers", name=a_, marker=dict(color=ACOL[a_], size=10, line=dict(color="#fff", width=1)), customdata=np.stack([p_.EmployeeNumber, p_.net_gain], axis=1),
                                hovertemplate="employee %{customdata[0]}<br>risk %{x:.0%} · income $%{y:,.0f}<br>net gain $%{customdata[1]:,.0f}<extra></extra>"))
    sc.update_xaxes(title="predicted risk", tickformat=".0%"); sc.update_yaxes(title="monthly income ($)", tickprefix="$")
    st.plotly_chart(charts.finish(sc, 460, "Risk × pay map of the plan"), width="stretch")

    kit.section("The plan", None, "clipboard")
    f1, f2, f3 = st.columns([1.4, 1.4, 1])
    fd = f1.multiselect("Department", sorted(plan.Department.unique()), default=sorted(plan.Department.unique()))
    fa = f2.multiselect("Action", acts, default=acts)
    srt = f3.selectbox("Sort by", ["net_gain", "risk", "cost", "return_per_dollar"])
    v = plan[plan.Department.isin(fd) & plan.action.isin(fa)].sort_values(srt, ascending=False)
    st.caption(f"{len(v)} of {len(plan)} employees shown")
    st.dataframe(v.drop(columns=["idx"]).round(3), width="stretch", hide_index=True, column_config={
        "risk": st.column_config.ProgressColumn("risk", min_value=0, max_value=1, format="percent"), "cost": st.column_config.NumberColumn("cost ($)", format="$%d"),
        "net_gain": st.column_config.NumberColumn("net gain ($)", format="$%d"), "gross": st.column_config.NumberColumn("gross ($)", format="$%d")})
    st.download_button("Download this plan (CSV)", v.drop(columns=["idx"]).to_csv(index=False), "retention_plan_live.csv", "text/csv", icon=":material/download:")
    kit.next_step("views/scenarios.py", "Continue: stress-test the plan", "A plan is only useful if it survives wrong assumptions. Next we try to break it.")
    kit.footer()


render()
