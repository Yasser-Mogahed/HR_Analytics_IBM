import plotly.graph_objects as go, streamlit as st
from components import badges
from utils import data, style, charts
from utils.optimizer import solve

def render():
    style.hero("Optimizer lab", "Change the assumptions and the integer-programming model re-plans who gets which action.")
    df = data.need(data.employees(), "employees_scored.csv")
    if "risk_drop__Overtime relief" not in df:
        data.missing("employees_scored.csv (with risk_drop columns)"); st.stop()
    c = st.columns(4)
    budget = c[0].slider("Budget ($)", 25_000, 400_000, 150_000, 5_000)
    repl = c[1].slider("Replacement cost (% of salary)", 25, 100, 50, 5) / 100
    eff = c[2].slider("Action effectiveness (%)", 20, 100, 50, 5) / 100
    mult = c[3].slider("Action cost multiplier", .5, 1.5, 1.0, .05)
    badges.assumption("Budget, replacement cost, effectiveness and action costs are assumptions")
    with st.spinner("Solving the assignment problem..."):
        plan, k = solve(df, budget, repl, eff, mult)
    m = st.columns(5)
    m[0].metric("Net savings", charts.usd(k["net"])); m[1].metric("ROI", f"{k['roi']:.2f}x")
    m[2].metric("Leavers prevented", f"{k['prevented']:.1f}"); m[3].metric("Cost per retained", charts.usd(k["per_retained"]))
    m[4].metric("Riskiest 20% covered", f"{k['coverage']:.0%}", f"{k['supported']} supported", delta_color="off")
    a, b = st.columns(2)
    with a:
        if len(plan):
            g = plan.groupby(["Department", "action"]).cost.sum().reset_index()
            deps, acts = list(g.Department.unique()), list(g.action.unique())
            labels = ["Budget"] + acts + deps
            src = [0] * len(acts) + [1 + acts.index(r.action) for r in g.itertuples()]
            tgt = [1 + i for i in range(len(acts))] + [1 + len(acts) + deps.index(r.Department) for r in g.itertuples()]
            val = [plan[plan.action == x].cost.sum() for x in acts] + g.cost.tolist()
            f = go.Figure(go.Sankey(node=dict(label=labels, color=[charts.BLUE] + [charts.ORANGE] * len(acts) + [charts.AQUA] * len(deps), pad=18),
                                    link=dict(source=src, target=tgt, value=val, color="rgba(139,151,171,.25)")))
            st.plotly_chart(charts.finish(f, 400, "Where the money goes: budget to action to department"), width="stretch")
        else:
            st.info("No action pays for itself under these assumptions.")
    with b:
        sc = data.csv("strategy_comparison.csv", index_col=0)
        if sc is not None:
            s = sc["net savings ($)"].sort_values()
            f = go.Figure(go.Bar(x=s.values, y=s.index, orientation="h", marker_color=[charts.AQUA if "MILP" in i else charts.GREY for i in s.index],
                                 text=[charts.usd(v) for v in s.values], textposition="outside", cliponaxis=False))
            st.plotly_chart(charts.finish(f, 400, "Strategy race at the base case ($150k)"), width="stretch")
    style.sowhat("Blanket raises and random targeting lose money. Spending the same budget on the right people with the right action is what creates the return.")
    if len(plan):
        st.markdown("**The plan**")
        st.dataframe(plan.sort_values("net_gain", ascending=False).round(2), width="stretch", hide_index=True)
        st.download_button("Download this plan (CSV)", plan.to_csv(index=False), "retention_plan_live.csv", "text/csv")
render()
