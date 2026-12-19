import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from ui import kit
from utils import charts, data, optimizer as opt, state

ATTRS = ["Gender", "AgeBand", "MaritalStatus", "IncomeBand", "Department"]
NICE = {"AgeBand": "Age band", "IncomeBand": "Income quintile", "MaritalStatus": "Marital status", "Gender": "Gender", "Department": "Department"}


def audit(plan):
    df = data.employees()
    sel = df.EmployeeNumber.isin(plan.EmployeeNumber)
    rows = []
    for a in ATTRS:
        g = df.assign(sel=sel).groupby(a).agg(total=("sel", "size"), selected=("sel", "sum"), observed=("Attrition_flag", "mean"), risk=("risk", "mean")).reset_index().rename(columns={a: "group"})
        g["attribute"] = a; g["rate"] = g.selected / g.total
        rows.append(g)
    return pd.concat(rows, ignore_index=True)


def render():
    kit.header("STEP 06 · DECIDE", "scale", "Fairness and equity",
               "Age, gender and marital status were never model inputs. But a plan that maximises savings can still leave groups out. We audit who is reached, and price what it would cost to reach them.", "Responsible analytics")
    kit.assumption_bar()
    plan, kp, meta = state.current()
    if plan.empty:
        st.info("The current plan is empty, so there is nothing to audit. Relax the assumptions in the sidebar."); st.stop()
    au = audit(plan)
    ratios = au.groupby("attribute").rate.agg(["min", "max"]); ratios["ratio"] = np.where(ratios["max"] > 0, ratios["min"] / ratios["max"], 0)
    zero = au[au.selected == 0]
    passing = int((ratios.ratio >= .8).sum())
    kit.kpis([
        dict(label="Groups the plan gives nothing to", value=f"{len(zero)}", icon="alert", tone="coral", hint=", ".join(kit.group_label(r.attribute, r.group) for r in zero.itertuples()) or "none"),
        dict(label="Attributes passing the four-fifths rule", value=f"{passing} of {len(ratios)}", icon="scale", tone="amber" if passing < len(ratios) else "aqua", hint="lowest group rate ÷ highest group rate ≥ 0.8"),
        dict(label="Highest-need group", value=f"{au.loc[au.observed.idxmax(), 'observed']:.0%}", icon="exit", tone="coral", hint=f"attrition among {kit.group_label(au.loc[au.observed.idxmax(), 'attribute'], au.loc[au.observed.idxmax(), 'group'])}"),
        dict(label="Protected attributes used by the model", value="0", icon="lock", tone="aqua", hint="Age, gender, marital status: audit only"),
    ])

    kit.section("Need versus reach", "Each bubble is a group. Above the diagonal, the plan reaches the group more than its attrition would suggest; below it, less.", "target")
    f = go.Figure()
    palette = {"Gender": charts.VIOLET, "AgeBand": charts.CORAL, "MaritalStatus": charts.AMBER, "IncomeBand": charts.BLUE, "Department": charts.AQUA}
    for a in ATTRS:
        g = au[au.attribute == a]
        f.add_trace(go.Scatter(x=g.observed, y=g.rate, mode="markers+text", name=NICE[a], text=g.group, textposition="top center", textfont=dict(size=10, color="#b3c2e2"),
                               marker=dict(size=np.sqrt(g.total) * 1.6, color=palette[a], opacity=.78, line=dict(color="#fff", width=1)),
                               hovertemplate="%{text}<br>observed attrition %{x:.0%}<br>selected by the plan %{y:.1%}<extra></extra>"))
    lim = max(au.observed.max(), au.rate.max()) * 1.1
    f.add_trace(go.Scatter(x=[0, lim], y=[0, lim], mode="lines", line=dict(dash="dash", color=charts.GREY), name="reach = need", hoverinfo="skip"))
    f.update_xaxes(title="observed attrition in the group", tickformat=".0%", range=[0, lim]); f.update_yaxes(title="share of the group selected by the plan", tickformat=".0%", range=[-.01, au.rate.max() * 1.3])
    st.plotly_chart(charts.finish(f, 500, "Who the plan reaches", "bubble size = number of employees in the group"), width="stretch")

    kit.section("Audit any attribute", None, "search")
    a1, a2 = st.columns([1, 3], gap="large")
    with a1:
        attr = st.radio("Audit by", ATTRS, index=1, format_func=lambda x: NICE[x])
        r = ratios.loc[attr]
        kit.chips([kit.chip(f"ratio {r.ratio:.2f}", "aqua" if r.ratio >= .8 else "coral"), kit.chip("passes four-fifths" if r.ratio >= .8 else "fails four-fifths", "aqua" if r.ratio >= .8 else "coral")])
        st.caption("The four-fifths rule is a screening heuristic from employment law. Our plan allocates scarce spend by expected value, so a failure is a prompt to discuss, not a verdict.")
    with a2:
        g = au[au.attribute == attr]
        fig = go.Figure([go.Bar(x=g.group, y=g.rate, name="selected by the plan", marker_color=[charts.CORAL if v < .8 * g.rate.max() else charts.BLUE for v in g.rate], text=[f"{v:.1%}" for v in g.rate], textposition="outside"),
                         go.Scatter(x=g.group, y=g.observed, name="observed attrition", mode="lines+markers", line=dict(color=charts.AQUA, width=3), marker=dict(size=10)),
                         go.Scatter(x=g.group, y=g.risk, name="average predicted risk", mode="markers", marker=dict(size=11, symbol="diamond", color=charts.AMBER))])
        fig.update_yaxes(tickformat=".0%", title="share of group")
        st.plotly_chart(charts.finish(fig, 380, f"Selection rate vs need by {NICE[attr].lower()}", "orange bars are below 80% of the best-served group"), width="stretch")
    st.dataframe(g[["group", "total", "selected", "rate", "observed", "risk"]].rename(columns=dict(group="Group", total="Employees", selected="Selected", rate="Selection rate", observed="Observed attrition", risk="Avg predicted risk")),
                 width="stretch", hide_index=True, column_config={c: st.column_config.ProgressColumn(c, min_value=0, max_value=1, format="percent") for c in ["Selection rate", "Observed attrition", "Avg predicted risk"]})
    worst = zero.iloc[0] if len(zero) else None
    if worst is not None:
        kit.insight(f"They have the highest attrition (up to <b>{zero.observed.max():.0%}</b>) but the <b>lowest salaries</b>, so replacing them costs least and keeping them is worth the least in dollars. "
                    "A pure-savings optimizer is blind to that. It is an efficiency-versus-equity decision for leadership, not a modelling error.", "coral", "scale", "Why it happens")

    kit.section("What would equity cost?", "Re-solve the plan live with an equity lever, keeping every other assumption and rule in your sidebar.", "wallet")
    args = state.solve_args()
    base_args = {**args, "reserve": 0.0}
    base_p, base_k, _ = opt.solve(**base_args)
    levers = []
    steps = [0, .10, .20, .30, .40]
    for res in steps:
        p, kk, mm = opt.solve(**{**args, "reserve": res})
        if mm["status"] == "Infeasible":
            continue
        levers.append(dict(reserve=res, net=kk["net"], cost_of_equity=base_k["net"] - kk["net"], q1=int((p.IncomeBand == "Q1 lowest").sum()), young=int((p.AgeBand == "18-25").sum()), people=kk["supported"], q1_share=float(p.loc[p.IncomeBand == "Q1 lowest", "cost"].sum() / p.cost.sum()) if len(p) else 0))
    L = pd.DataFrame(levers)
    if len(L):
        fig = go.Figure([go.Bar(x=[f"{r:.0%}" for r in L.reserve], y=L.net, name="net savings", marker_color=charts.BLUE, text=[charts.usd(v, True) for v in L.net], textposition="outside", yaxis="y"),
                         go.Scatter(x=[f"{r:.0%}" for r in L.reserve], y=L.q1, name="lowest-income employees supported", mode="lines+markers", line=dict(color=charts.AQUA, width=4), marker=dict(size=11), yaxis="y2")])
        fig.update_layout(legend=dict(orientation="h", x=0, xanchor="left", y=-0.25, yanchor="top"), yaxis=dict(title="net savings ($)", tickformat="$~s", range=[0, L.net.max() * 1.2]), yaxis2=dict(title="people supported", overlaying="y", side="right", showgrid=False, range=[0, max(L.q1.max() * 1.3, 5)]))
        fig.update_xaxes(title="share of the budget reserved for the lowest-income quintile")
        c, d = st.columns([3, 2], gap="large")
        c.plotly_chart(charts.finish(fig, 430, "The efficiency–equity frontier", "reserve more of the budget for the lowest-income quintile and watch the trade-off"), width="stretch")
        with d:
            pick = st.select_slider("Reserve for the lowest-income quintile", options=[f"{r:.0%}" for r in L.reserve], value="20%" if 0.2 in L.reserve.values else f"{L.reserve.iloc[min(2, len(L) - 1)]:.0%}")
            row = L[np.isclose(L.reserve, float(pick.strip("%")) / 100)].iloc[0]
            kit.card(f"Reserve {pick} of the budget", f"Supports <b>{int(row.q1)}</b> lowest-income employees and <b>{int(row.young)}</b> aged 18–25. "
                     f"Expected net savings fall by <b>{charts.usd(row.cost_of_equity)}</b> ({row.cost_of_equity / base_k['net']:.1%}), from {charts.usd(base_k['net'], True)} to {charts.usd(row.net, True)}.", "scale", "violet",
                     f"{int(row.people)} people supported in total.")
        kit.insight("This is the <b>price of equity</b>: a few percent of expected savings buys a plan that reaches people the pure optimum ignores. The model cannot decide whether that is worth it; leadership can, with the cost in front of them.", "violet", "scale", "Decision")

    kit.section("Equity levers compared", "The same four levers as notebook Part 7.4b, solved live on your assumptions.", "layers")
    q1m = opt.mats()["q1"]
    scen = {"Base plan": args, "Replacement-cost floor $20,000": {**args, "floor": 20_000, "reserve": 0.0}, "Reserve 20% for lowest-income quintile": {**args, "reserve": .20}, "Double the budget": {**args, "budget": args["budget"] * 2, "reserve": 0.0}}
    rows = []
    for nm, a in scen.items():
        p, kk, mm = opt.solve(**a)
        rows.append({"lever": nm, "people": kk["supported"], "spend ($)": kk["cost"], "lowest-income supported": int((p.IncomeBand == "Q1 lowest").sum()), "aged 18-25 supported": int((p.AgeBand == "18-25").sum()),
                     "sales reps supported": int((p.JobRole == "Sales Representative").sum()), "net savings ($)": kk["net"], "vs base plan ($)": kk["net"] - base_k["net"]})
    st.dataframe(pd.DataFrame(rows).round(0), width="stretch", hide_index=True, column_config={"spend ($)": st.column_config.NumberColumn(format="$%d"), "net savings ($)": st.column_config.NumberColumn(format="$%d"), "vs base plan ($)": st.column_config.NumberColumn(format="$%d")})
    kit.insight("A replacement-cost <b>floor</b> alone barely changes who is chosen, because the very low salaries still make these roles poor value per dollar. A <b>reserve</b> works directly. A bigger budget helps everyone but only reaches the lowest quintile late, since they are the last people the optimizer funds.", "blue", "info", "Reading")
    kit.next_step("views/recommendations.py", "Continue: the action plan", "We know the trade-offs. Now the plan, the rollout and the decisions leadership has to make.")
    kit.footer()


render()
