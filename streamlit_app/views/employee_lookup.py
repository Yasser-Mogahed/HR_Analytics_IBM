import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from ui import kit
from utils import charts, data, model, optimizer as opt, state


def render():
    kit.header("STEP 07 · ACT", "user", "Employee lookup",
               "Pick any employee to see their risk, why the model scores them that way, what each action would be worth, and whether the budget-constrained plan funds them.", "Individual view")
    kit.assumption_bar()
    df = data.employees(); A = state.A()
    plan, kp, meta = state.current()
    cutoff = float(plan.return_per_dollar.min()) if len(plan) else 0.0
    with st.container(border=True):
        f1, f2, f3, f4 = st.columns([1.2, 1.2, 1.2, 2])
        dep = f1.selectbox("Department", ["All"] + sorted(df.Department.unique()))
        seg = f2.selectbox("Risk band", ["All"] + ["Very high (>50%)", "High (25-50%)", "Moderate (10-25%)", "Low (<10%)"])
        stat = f3.selectbox("Plan status", ["All", "In the plan", "Not in the plan"])
        pool = df.copy()
        if dep != "All": pool = pool[pool.Department == dep]
        if seg != "All": pool = pool[pool.risk_segment == seg]
        inplan = set(plan.EmployeeNumber)
        if stat == "In the plan": pool = pool[pool.EmployeeNumber.isin(inplan)]
        elif stat == "Not in the plan": pool = pool[~pool.EmployeeNumber.isin(inplan)]
        pool = pool.sort_values("risk", ascending=False)
        if pool.empty:
            st.info("No employee matches these filters."); st.stop()
        fmt = {r.EmployeeNumber: f"#{r.EmployeeNumber} · {r.JobRole} · {r.risk:.0%} risk" for r in pool.itertuples()}
        ids = pool.EmployeeNumber.tolist()
        first = next((n for n in plan.EmployeeNumber if n in set(ids)), ids[0]) if len(plan) else ids[0]
        emp = f4.selectbox(f"Employee ({len(pool)} match)", ids, index=ids.index(first), format_func=fmt.get)
    e = df[df.EmployeeNumber == emp].iloc[0]
    i, opts = opt.employee_options(int(emp), A["repl"], A["eff"], A["cmult"], A["floor"])
    in_plan = int(emp) in inplan
    pct = float((df.risk < e.risk).mean())
    peers = df[df.JobRole == e.JobRole].risk.mean()

    left, right = st.columns([2, 3], gap="large")
    with left:
        st.plotly_chart(charts.gauge(round(e.risk * 100, 1), "Predicted risk of leaving", color=charts.CORAL if e.risk >= .25 else charts.BLUE, ref=round(df.Attrition_flag.mean() * 100, 1), h=270), width="stretch")
        kit.card(f"{e.JobRole}", f"<b>{e.Department}</b> · job level {int(e.JobLevel)}<br>Income <b>${e.MonthlyIncome:,.0f}</b>/month · <b>{int(e.YearsAtCompany)}</b> years here · {int(e.YearsSinceLastPromotion)} since promotion<br>"
                 f"Overtime: <b>{e.OverTime}</b> · travel: {e.BusinessTravel.replace('_', ' ')} · stock options: {int(e.StockOptionLevel)}<br>Work-life balance {int(e.WorkLifeBalance)}/4 · job satisfaction {int(e.JobSatisfaction)}/4", "user", "blue",
                 f"Risk band: <b>{e.risk_segment}</b> · riskier than {pct:.0%} of employees · same-role average {peers:.0%}")
    with right:
        if in_plan:
            r = plan[plan.EmployeeNumber == emp].iloc[0]
            kit.card("Funded by the optimal plan", f"<b>{r.action}</b> for <b>{charts.usd(r.cost)}</b>. Expected risk drop <b>{r.risk_drop_pp:.1f} pts</b>, expected net gain <b>{charts.usd(r.net_gain)}</b> ({r.return_per_dollar:.1f}x per dollar).", "check", "aqua",
                     f"Plan cut-off: actions returning at least {cutoff:.1f}x are funded at this budget.")
        else:
            if opts.empty or opts.net_gain.max() <= 0:
                kit.card("Not funded: no action pays for itself", "Under the current assumptions every available action costs more than the expected savings for this person.", "alert", "coral")
            else:
                b = opts.loc[opts.net_gain.idxmax()]
                kit.card("Not funded at this budget", f"Their best action, <b>{b.action}</b>, would return <b>{b.ret:.1f}x</b> per dollar, below the plan's cut-off of <b>{cutoff:.1f}x</b>. Other employees use the same dollars better. "
                         f"With a larger budget they could be funded.", "clock", "amber")
        st.write("")
        if not opts.empty:
            o = opts.sort_values("net_gain")
            fig = go.Figure(go.Bar(x=o.net_gain, y=o.action, orientation="h", marker_color=[charts.AQUA if v > 0 else charts.CORAL for v in o.net_gain],
                                   text=[f"{charts.usd(g)} · cost {charts.usd(c)}" for g, c in zip(o.net_gain, o.cost)], textposition="outside", cliponaxis=False))
            fig.add_vline(x=0, line_color="#e8eefc", opacity=.6); fig.update_xaxes(title="expected net gain if chosen ($)", range=[min(o.net_gain.min() * 2.4, -500), max(o.net_gain.max(), 1) * 2.0])
            st.plotly_chart(charts.finish(fig, 300, "What each action is worth for this person"), width="stretch")
    d1, d2 = st.columns(2, gap="large")
    with d1:
        drv = model.drivers(df[df.EmployeeNumber == emp].head(1))
        if drv is not None:
            drv = drv.sort_values(key=abs, ascending=False).head(8).sort_values()
            fig = go.Figure(go.Bar(x=drv.values, y=drv.index, orientation="h", marker_color=[charts.CORAL if v > 0 else charts.BLUE for v in drv.values], text=[f"{v:+.2f}" for v in drv.values], textposition="outside", cliponaxis=False))
            fig.add_vline(x=0, line_color="#e8eefc", opacity=.6); fig.update_xaxes(title="push on the log-odds vs the average employee", range=[min(drv.min() * 1.3, -.2), max(drv.max() * 1.3, .2)])
            st.plotly_chart(charts.finish(fig, 380, "Why this score?", "orange pushes risk up, blue pulls it down"), width="stretch")
    with d2:
        comp = pd.DataFrame({"who": ["This employee", "Same role", "Same dept.", "Company"],
                             "risk": [e.risk, peers, df[df.Department == e.Department].risk.mean(), df.risk.mean()]})
        fig = go.Figure(go.Bar(x=comp.who, y=comp.risk, marker_color=[charts.CORAL, charts.BLUE, charts.BLUE, "#4a628f"], text=[f"{v:.0%}" for v in comp.risk], textposition="outside"))
        fig.update_yaxes(tickformat=".0%", range=[0, max(comp.risk.max() * 1.3, .1)])
        st.plotly_chart(charts.finish(fig, 380, "How does this compare?", f"average risk of employees in the same role ({e.JobRole}), department and company"), width="stretch")

    kit.section("Watch-list: high risk, not funded", "The riskiest people the current budget does not reach, and why.", "alert")
    wl = df[~df.EmployeeNumber.isin(inplan)].sort_values("risk", ascending=False).head(15)
    rows = []
    for r in wl.itertuples():
        _, o = opt.employee_options(int(r.EmployeeNumber), A["repl"], A["eff"], A["cmult"], A["floor"])
        if o.empty or o.net_gain.max() <= 0:
            best, why, ratio = "none", "no action pays for itself (low salary = cheap to replace)", 0.0
        else:
            b = o.loc[o.net_gain.idxmax()]; best, ratio = b.action, b.ret
            why = f"best return {ratio:.1f}x is below the cut-off {cutoff:.1f}x"
        rows.append({"Employee": r.EmployeeNumber, "Role": r.JobRole, "Risk": r.risk, "Income ($/mo)": r.MonthlyIncome, "Best action": best, "Why not funded": why})
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True, column_config={"Risk": st.column_config.ProgressColumn("Risk", min_value=0, max_value=1, format="percent"),
                                                                                    "Income ($/mo)": st.column_config.NumberColumn(format="$%d")})
    kit.insight("Risk alone does not earn a place in the plan. Expected savings depend on <b>risk × what a retained person is worth × how much of the risk an action removes</b>. Many high-risk, low-paid employees are left out for that reason.", "amber", "bulb", "Reading")
    kit.next_step("views/recommendations.py", "Continue: the action plan", "Now we turn the analysis into a plan HR can start on Monday.")
    kit.footer()


render()
