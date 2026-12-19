import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from ui import kit
from utils import charts, data, optimizer as opt, state

SCEN = {"Pessimistic": dict(eff=.25, repl=.30, cmult=1.25), "Base case": dict(eff=.50, repl=.50, cmult=1.0), "Optimistic": dict(eff=.75, repl=1.0, cmult=.75)}
SC_COL = {"Pessimistic": charts.CORAL, "Base case": charts.BLUE, "Optimistic": charts.AQUA}


def render():
    kit.header("STEP 05 · DECIDE", "flask", "Scenarios and robustness",
               "The inputs that drive the dollars (effectiveness, replacement cost, action costs) are assumptions. Here we vary them, one at a time, together, and at random, to see whether the plan still makes sense.", "Stress test")
    sw = data.csv("budget_sweep.csv"); tor = data.csv("sensitivity_tornado.csv"); grid = data.csv("scenario_budget_x_effectiveness.csv", index_col=0)
    mcf = data.csv("monte_carlo.csv", index_col=0); pol = data.csv("policy_scenarios.csv"); rob = data.csv("robustness.csv"); k0 = data.kpis()
    A = state.A()
    plan, kp, meta = state.current()
    t1, t2, t3, t4, t5 = st.tabs(["Budget curve", "Sensitivity", "Scenario builder", "Monte Carlo", "Policy rules"])

    with t1:
        kit.insight("This curve uses the <b>notebook base assumptions</b> (50% effectiveness, 50% replacement cost) and varies only the budget. The dot is where your current budget lands.", "blue", "info", "Note")
        fig = go.Figure()
        cols = {"Optimized (MILP)": charts.AQUA, "Greedy by return": charts.BLUE, "Top-risk first": charts.AMBER, "Overtime relief rule": charts.VIOLET, "Random targeting": "#6b7da3", "Blanket raise": charts.CORAL, "Do nothing": "#3a4a6d"}
        for c in sw.columns[1:]:
            opt_ = "MILP" in c
            fig.add_scatter(x=sw.budget, y=sw[c], name=c, mode="lines+markers" if opt_ else "lines", line=dict(width=5 if opt_ else 1.8, color=cols.get(c)), marker=dict(size=8))
        gain = sw["Optimized (MILP)"].diff() / sw.budget.diff()
        flat = gain < .25 * gain.iloc[1]
        sat = float(sw.budget[flat].min()) if flat.any() else None
        if sat: fig.add_vline(x=sat, line_dash="dot", line_color=charts.AMBER, annotation_text=f"returns flatten near ${sat:,.0f}")
        base_k = opt.solve(budget=A["budget"])[1]
        fig.add_trace(go.Scatter(x=[A["budget"]], y=[base_k["net"]], mode="markers", name="your budget (base economics)", marker=dict(size=17, color=charts.CORAL, line=dict(color="#fff", width=2))))
        fig.update_xaxes(tickformat="$~s", title="budget"); fig.update_yaxes(tickformat="$~s", title="net savings"); fig.update_layout(legend=dict(orientation="h", x=0, xanchor="left", y=-0.2, yanchor="top"))
        st.plotly_chart(charts.finish(fig, 460, "Net savings as the budget grows"), width="stretch")
        m = (sw["Optimized (MILP)"].diff() / sw.budget.diff()).dropna()
        mm = go.Figure(go.Bar(x=[f"${a / 1000:,.0f}K → ${b / 1000:,.0f}K" for a, b in zip(sw.budget[:-1], sw.budget[1:])], y=m.values, marker_color=[charts.AQUA if v > .25 * m.iloc[0] else "#4a628f" for v in m.values],
                              text=[f"${v:.2f}" for v in m.values], textposition="outside", cliponaxis=False))
        mm.update_yaxes(title="extra net savings per extra $1", tickprefix="$")
        st.plotly_chart(charts.finish(mm, 340, "What does the next dollar buy?", "marginal net savings of the optimized plan"), width="stretch")
        kit.insight(f"The first $25K returns about <b>${m.iloc[0]:.2f}</b> of net savings per dollar; beyond roughly <b>${sat:,.0f}</b> the best remaining people are no longer worth their action cost." if sat else "Returns keep falling as the budget grows.", "aqua", "trend", "So what")

    with t2:
        base = k0["net savings ($)"]; t = tor.sort_values("swing")
        a, b = st.columns(2, gap="large")
        f = go.Figure([go.Bar(y=t.factor, x=t.pessimistic - base, orientation="h", name="pessimistic", marker_color=charts.CORAL, text=[charts.usd(v - base, True) for v in t.pessimistic], textposition="outside", cliponaxis=False),
                       go.Bar(y=t.factor, x=t.optimistic - base, orientation="h", name="optimistic", marker_color=charts.BLUE, text=[charts.usd(v - base, True) for v in t.optimistic], textposition="outside", cliponaxis=False)])
        f.update_layout(barmode="relative"); f.update_xaxes(title="change in net savings vs base ($)", range=[(t.pessimistic - base).min() * 1.5, (t.optimistic - base).max() * 1.35])
        a.plotly_chart(charts.finish(f, 430, "Tornado: what moves the result", f"base net savings {charts.usd(base, True)}"), width="stretch")
        z = grid.copy()
        h = go.Figure(go.Heatmap(z=z.values, x=[f"effectiveness {c}" for c in z.columns], y=z.index.tolist(), text=[[charts.usd(v, True) for v in r] for r in z.values], texttemplate="%{text}",
                                 colorscale=[[0, "#10285a"], [.5, "#2f7df6"], [1, "#19d3b0"]], xgap=4, ygap=4, colorbar=dict(title="net $", tickprefix="$")))
        b.plotly_chart(charts.finish(h, 430, "Budget × effectiveness", "net savings of the re-optimized plan"), width="stretch")
        worst = t.sort_values("swing", ascending=False).iloc[0]
        kit.insight(f"<b>{worst.factor.split(' (')[0]}</b> moves the answer most (swing {charts.usd(worst.swing, True)}), then effectiveness. In every pessimistic case the plan still has a <b>positive</b> net return, but its size is very uncertain: "
                    "a pilot that measures what each action really changes is the most valuable next step.", "amber", "alert", "So what")
        if rob is not None:
            st.markdown("**Does the plan survive wrong assumptions?** Keep the base plan versus re-plan with the new assumptions.")
            r = rob.copy()
            st.dataframe(r.round(2), width="stretch", hide_index=True)

    with t3:
        st.markdown("Three complete worlds are solved live at your budget. The people and the money can change a lot, even though the method does not.")
        res = {}
        for nm, s in SCEN.items():
            p, kk, _ = opt.solve(A["budget"], s["repl"], s["eff"], s["cmult"])
            res[nm] = (p, kk)
        basep = res["Base case"][0]
        rows = []
        for nm, (p, kk) in res.items():
            inter = len(set(p.EmployeeNumber) & set(basep.EmployeeNumber)); union = len(set(p.EmployeeNumber) | set(basep.EmployeeNumber))
            V, C, G = opt.economics(SCEN[nm]["repl"], SCEN[nm]["eff"], SCEN[nm]["cmult"])
            kept = opt._kpis(basep.idx.values, [opt.mats()["acts"].index(a) for a in basep.action], V, C, SCEN[nm]["eff"], A["budget"]) if len(basep) else dict(net=0)
            rows.append(dict(scenario=nm, effectiveness=SCEN[nm]["eff"], replacement_cost=SCEN[nm]["repl"], action_cost_x=SCEN[nm]["cmult"], people=kk["supported"], net_reoptimized=kk["net"], net_if_base_plan_kept=kept["net"],
                             regret=kk["net"] - kept["net"], roi=kk["roi"], same_people=inter / union if union else 1.0))
        R = pd.DataFrame(rows)
        a, b = st.columns(2, gap="large")
        fig = go.Figure([go.Bar(x=R.scenario, y=R.net_reoptimized, name="re-optimized for this world", marker_color=[SC_COL[s] for s in R.scenario], text=[charts.usd(v, True) for v in R.net_reoptimized], textposition="outside"),
                         go.Bar(x=R.scenario, y=R.net_if_base_plan_kept, name="base plan kept", marker_color="rgba(232,238,252,.35)", text=[charts.usd(v, True) for v in R.net_if_base_plan_kept], textposition="outside")])
        fig.update_layout(barmode="group", legend=dict(orientation="h", x=0, xanchor="left", y=-0.14, yanchor="top")); fig.update_yaxes(tickformat="$~s", range=[min(0, R.net_if_base_plan_kept.min() * 1.3), max(R.net_reoptimized.max(), R.net_if_base_plan_kept.max()) * 1.2])
        a.plotly_chart(charts.finish(fig, 400, "Net savings in three worlds", f"at a {charts.usd(A['budget'], True)} budget"), width="stretch")
        fig = go.Figure(go.Bar(x=R.scenario, y=R.same_people, marker_color=[SC_COL[s] for s in R.scenario], text=[f"{v:.0%}" for v in R.same_people], textposition="outside"))
        fig.update_yaxes(tickformat=".0%", range=[0, 1.15], title="overlap with the base-case plan")
        b.plotly_chart(charts.finish(fig, 400, "Same people in every world?", "Jaccard overlap of the selected employees"), width="stretch")
        st.dataframe(R.rename(columns=dict(scenario="Scenario", effectiveness="Effectiveness", replacement_cost="Replacement cost", action_cost_x="Action cost ×", people="People", net_reoptimized="Net (re-optimized $)", net_if_base_plan_kept="Net (base plan kept $)", regret="Regret ($)", roi="ROI", same_people="Same people")).round(2),
                     width="stretch", hide_index=True, column_config={"Net (re-optimized $)": st.column_config.NumberColumn(format="$%d"), "Net (base plan kept $)": st.column_config.NumberColumn(format="$%d"), "Regret ($)": st.column_config.NumberColumn(format="$%d"),
                                                                           "ROI": st.column_config.NumberColumn(format="%.2fx"), "Same people": st.column_config.NumberColumn(format="percent"), "Effectiveness": st.column_config.NumberColumn(format="percent"), "Replacement cost": st.column_config.NumberColumn(format="percent")})
        pe, op = R.set_index("scenario").loc["Pessimistic"], R.set_index("scenario").loc["Optimistic"]
        kit.insight(f"<b>Regret</b> is what we lose by keeping the base plan when the world turns out different. In the pessimistic world the base plan would make <b>{charts.usd(pe.net_if_base_plan_kept, True)}</b> instead of <b>{charts.usd(pe.net_reoptimized, True)}</b> if re-planned, "
                    f"and only <b>{pe.same_people:.0%}</b> of the chosen people stay the same ({op.same_people:.0%} in the optimistic world). "
                    "So the dollar result is very sensitive to the assumptions, and the plan should be <b>re-run as evidence arrives</b>. A pilot that measures real effectiveness tells us which world we are in.", "amber", "alert", "So what")

    with t4:
        sims = opt.mc_of_plan(plan)
        if plan.empty:
            st.info("The current plan is empty.")
        else:
            pw = (sims > 0).mean()
            kit.kpis([dict(label="Probability of a positive return", value=f"{pw:.1%}", icon="shield", tone="aqua"), dict(label="5th percentile", value=charts.usd(np.percentile(sims, 5), True), icon="alert", tone="coral", hint="a bad draw"),
                      dict(label="Median", value=charts.usd(np.median(sims), True), icon="target", tone="blue"), dict(label="95th percentile", value=charts.usd(np.percentile(sims, 95), True), icon="star", tone="violet", hint="a good draw"),
                      dict(label="Mean", value=charts.usd(sims.mean(), True), icon="dollar", tone="amber")])
            fig = go.Figure(go.Histogram(x=sims, nbinsx=60, marker_color=charts.BLUE, opacity=.9))
            fig.add_vline(x=0, line_color=charts.CORAL, line_width=2, annotation_text="break-even"); fig.add_vline(x=float(np.median(sims)), line_dash="dot", line_color="#fff", annotation_text="median")
            fig.update_xaxes(tickprefix="$", title="net savings, one simulated world"); fig.update_yaxes(title="simulations")
            a, b = st.columns([3, 2], gap="large")
            a.plotly_chart(charts.finish(fig, 400, "2,000 simulated worlds for your current plan", "effectiveness 10–75%, replacement cost 30–100%, action costs ±25%, employee-level noise"), width="stretch")
            with b:
                f = go.Figure()
                for nm, row in mcf.iterrows():
                    f.add_trace(go.Scatter(x=[row.iloc[1], row.iloc[3]], y=[nm] * 2, mode="lines", line=dict(width=14, color=charts.AQUA if "MILP" in nm else "#4a628f"), showlegend=False))
                    f.add_trace(go.Scatter(x=[row.iloc[2]], y=[nm], mode="markers", marker=dict(size=14, color="#fff"), showlegend=False))
                f.add_vline(x=0, line_dash="dash", line_color=charts.CORAL); f.update_xaxes(tickprefix="$")
                st.plotly_chart(charts.finish(f, 400, "Base-case plans compared", "5th–95th percentile, dot = median"), width="stretch")
            kit.insight(f"Across 2,000 random combinations of assumptions, your plan earns money in <b>{pw:.1%}</b> of worlds. Random targeting almost never does ({mcf.iloc[-1, -1]:.1%}).", "aqua", "shield", "So what")

    with t5:
        if pol is not None:
            v = pol.sort_values("net savings ($)")
            fig = go.Figure(go.Bar(x=v["net savings ($)"], y=v.policy, orientation="h", marker_color=[charts.AQUA if c == 0 else charts.BLUE for c in v["cost of the policy ($)"]], text=[charts.usd(x, True) for x in v["net savings ($)"]], textposition="outside", cliponaxis=False))
            fig.update_xaxes(range=[v["net savings ($)"].min() * .9, v["net savings ($)"].max() * 1.08], tickprefix="$")
            a, b = st.columns([3, 2], gap="large")
            a.plotly_chart(charts.finish(fig, 380, "Net savings under each policy rule", "base assumptions, $150K"), width="stretch")
            with b:
                c = pol[pol["cost of the policy ($)"] > 0].sort_values("cost of the policy ($)")
                f = go.Figure(go.Bar(x=c["cost of the policy ($)"], y=c.policy, orientation="h", marker_color=charts.AMBER, text=[charts.usd(x) for x in c["cost of the policy ($)"]], textposition="outside", cliponaxis=False))
                st.plotly_chart(charts.finish(f, 380, "The price of each rule", "expected savings given up"), width="stretch")
            st.dataframe(pol.round(2), width="stretch", hide_index=True)
            kit.insight("Rules cost little: banning salary raises is <b>free</b> because the optimizer never chose them, and the others cost about 1–3% of net savings. Try the same rules live with the sidebar's <b>Policy rules</b>, or price equity on the Fairness page.", "violet", "scale", "So what")
    kit.next_step("views/fairness.py", "Continue: fairness and equity", "The plan is robust. But is it fair? We audit who it leaves out and price the fix.")
    kit.footer()


render()
