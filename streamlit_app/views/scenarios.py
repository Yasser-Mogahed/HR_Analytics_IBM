from utils import charts
import plotly.express as px, plotly.graph_objects as go, streamlit as st
from utils import data, style, charts

def render():
    style.hero("Scenarios and robustness", "The plan should survive wrong assumptions. Here is how much each one matters.")
    sw = data.need(data.csv("budget_sweep.csv"), "budget_sweep.csv")
    tor = data.need(data.csv("sensitivity_tornado.csv"), "sensitivity_tornado.csv")
    grid = data.need(data.csv("scenario_budget_x_effectiveness.csv", index_col=0), "scenario_budget_x_effectiveness.csv")
    mc = data.need(data.csv("monte_carlo.csv", index_col=0), "monte_carlo.csv")
    pol = data.csv("policy_scenarios.csv"); rob = data.csv("robustness.csv")
    t1, t2, t3, t4 = st.tabs(["Budget curve", "Sensitivity", "Monte Carlo", "Policies"])
    with t1:
        fig = go.Figure()
        for col in sw.columns[1:]:
            opt = "MILP" in col
            fig.add_scatter(x=sw.budget, y=sw[col], name=col, mode="lines+markers" if opt else "lines", line=dict(width=4 if opt else 1.5, color=charts.AQUA if opt else None))
        gain = sw["Optimized (MILP)"].diff() / sw.budget.diff()
        sat = sw.budget[gain < .25 * gain.iloc[1]].min() if (gain < .25 * gain.iloc[1]).any() else None
        if sat: fig.add_vline(x=sat, line_dash="dot", line_color=charts.ORANGE, annotation_text=f"returns flatten near ${sat:,.0f}")
        fig.update_xaxes(tickprefix="$"); fig.update_yaxes(tickprefix="$", title="net savings")
        st.plotly_chart(charts.finish(fig, 440, "Net savings as the budget grows"), width="stretch")
        style.sowhat("The first dollars buy the most. After the saturation point the best remaining employees are no longer worth their action cost.")
    with t2:
        a, b = st.columns(2)
        base = (data.js("kpis.json") or {}).get("net savings ($)", 0); t = tor.sort_values("swing")
        f = go.Figure([go.Bar(y=t.factor, x=t.pessimistic - base, orientation="h", name="pessimistic", marker_color=charts.ORANGE),
                       go.Bar(y=t.factor, x=t.optimistic - base, orientation="h", name="optimistic", marker_color=charts.BLUE)])
        f.update_layout(barmode="relative"); f.update_xaxes(title="change in net savings vs base ($)")
        a.plotly_chart(charts.finish(f, 420, "Tornado: what moves the result"), width="stretch")
        z = grid.copy(); z.columns = [c if "%" in str(c) else str(c) for c in z.columns]
        h = px.imshow(z, text_auto=",.0f", color_continuous_scale=["#14305f", "#3b8bf0", "#14d3a5"], aspect="auto", labels=dict(x="effectiveness", y="budget", color="net $"))
        b.plotly_chart(charts.finish(h, 420, "Budget by effectiveness (net savings, $)"), width="stretch")
        style.sowhat("Effectiveness is the biggest unknown. A pilot that measures how much each action really cuts attrition is the most valuable next step.")
    with t3:
        r = mc.iloc[0]
        c = st.columns(4)
        c[0].metric("Probability of a positive return", f"{r.iloc[-1]:.1%}"); c[1].metric("5th percentile", charts.usd(r.iloc[1]))
        c[2].metric("Median", charts.usd(r.iloc[2])); c[3].metric("95th percentile", charts.usd(r.iloc[3]))
        f = go.Figure()
        for name, row in mc.iterrows():
            f.add_trace(go.Scatter(x=[row.iloc[1], row.iloc[3]], y=[name] * 2, mode="lines", line=dict(width=12, color=charts.AQUA if "MILP" in name else charts.GREY), showlegend=False))
            f.add_trace(go.Scatter(x=[row.iloc[2]], y=[name], mode="markers", marker=dict(size=15, color="#fff"), showlegend=False))
        f.add_vline(x=0, line_dash="dash", line_color=charts.ORANGE); f.update_xaxes(tickprefix="$", title="net savings, 5th to 95th percentile (dot = median)")
        st.plotly_chart(charts.finish(f, 300, "2,000 simulated worlds"), width="stretch")
        if rob is not None: st.dataframe(rob, width="stretch", hide_index=True)
    with t4:
        if pol is not None:
            f = go.Figure(go.Bar(x=pol["net savings ($)"], y=pol.policy, orientation="h", marker_color=charts.BLUE, text=[charts.usd(v) for v in pol["net savings ($)"]], textposition="outside", cliponaxis=False))
            f.update_xaxes(range=[pol["net savings ($)"].min() * .9, pol["net savings ($)"].max() * 1.08])
            st.plotly_chart(charts.finish(f, 400, "Net savings under each policy constraint"), width="stretch")
            st.dataframe(pol.round(2), width="stretch", hide_index=True)
            style.sowhat("The 'cost of the policy' column is the price of fairness: what leadership gives up in expected savings to enforce each rule.")
from utils import charts
render()
