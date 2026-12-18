import plotly.graph_objects as go, streamlit as st
from components import gauges
from utils import data, style, charts
from utils.optimizer import ACTIONS

def render():
    style.hero("Employee lookup", "Pick an employee to see their risk and what each action would be worth.")
    df = data.need(data.employees(), "employees_scored.csv")
    plan = data.csv("retention_plan.csv")
    emp = st.selectbox("EmployeeNumber", sorted(df.EmployeeNumber.tolist()), index=0)
    e = df[df.EmployeeNumber == emp].iloc[0]
    a, b = st.columns([1, 2])
    with a:
        st.plotly_chart(gauges.gauge(round(e.risk * 100, 1), "Predicted attrition risk", color=charts.ORANGE if e.risk > .3 else charts.BLUE), width="stretch")
        st.markdown(f"**{e.JobRole}**, {e.Department}  \nIncome ${e.MonthlyIncome:,.0f}/month · {int(e.YearsAtCompany)} years here · overtime: {e.OverTime}  \nSegment: {e.risk_segment}")
    with b:
        gains = {x: e.get(f"net_gain__{x}") for x in ACTIONS}
        costs = {x: e.get(f"cost__{x}") for x in ACTIONS}
        names = [x for x in ACTIONS if gains[x] == gains[x] and costs[x] == costs[x]]
        f = go.Figure(go.Bar(x=[gains[x] for x in names], y=names, orientation="h", marker_color=[charts.AQUA if gains[x] > 0 else charts.ORANGE for x in names],
                             text=[f"{charts.usd(gains[x])}  (cost {charts.usd(costs[x])})" for x in names], textposition="outside", cliponaxis=False))
        f.add_vline(x=0, line_color="#e6ebf5"); f.update_xaxes(title="expected net gain if chosen ($)")
        st.plotly_chart(charts.finish(f, 320, "What each action is worth for this person"), width="stretch")
    inplan = plan is not None and emp in set(plan.EmployeeNumber)
    if inplan:
        r = plan[plan.EmployeeNumber == emp].iloc[0]
        st.success(f"Selected by the optimal plan: **{r.action}** for {charts.usd(r.cost)}, expected net gain {charts.usd(r.net_gain)}.")
    else:
        pos = [x for x in names if gains[x] > 0]
        st.info("Not selected by the budget-constrained plan." + (" A positive-return action exists but other employees beat it for the same dollars." if pos else " No action pays for itself for this person."))
render()
