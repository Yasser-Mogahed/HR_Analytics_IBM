import numpy as np, pandas as pd, plotly.graph_objects as go, streamlit as st
from utils import data, style, charts

def render():
    style.hero("The risk engine", "A calibrated logistic regression scores every employee. It was chosen over three tree models on PR-AUC, the right metric for a 16% minority class.")
    mc = data.need(data.csv("model_comparison.csv", index_col=0), "model_comparison.csv")
    df = data.need(data.employees(), "employees_scored.csv")
    m = mc.sort_values("pr_auc")
    fig = go.Figure(go.Bar(x=m.pr_auc, y=m.index, orientation="h", marker_color=[charts.BLUE if i == m.pr_auc.idxmax() else charts.GREY for i in m.index],
                           text=[f"{v:.3f}" for v in m.pr_auc], textposition="outside", cliponaxis=False))
    t1, t2, t3, t4 = st.tabs(["Model leaderboard", "Calibration and lift", "What drives risk", "Fairness audit"])
    with t1:
        st.plotly_chart(charts.finish(fig, 320, "PR-AUC by model (higher is better, no-skill = 0.16)"), width="stretch")
        st.dataframe(mc.round(3), width="stretch")
    with t2:
        d = df.assign(bin=pd.qcut(df.risk, 10, duplicates="drop")).groupby("bin", observed=True).agg(p=("risk", "mean"), o=("Attrition_flag", "mean"))
        c = go.Figure([go.Scatter(x=d.p, y=d.o, mode="lines+markers", name="model", line=dict(color=charts.BLUE, width=3)),
                       go.Scatter(x=[0, d.p.max()], y=[0, d.p.max()], name="perfect", line=dict(dash="dash", color=charts.GREY))])
        c.update_xaxes(title="predicted risk", tickformat=".0%"); c.update_yaxes(title="observed attrition", tickformat=".0%")
        s = df.sort_values("risk", ascending=False); gain = s.Attrition_flag.cumsum() / s.Attrition_flag.sum()
        gf = go.Figure([go.Scatter(x=np.arange(len(s)) / len(s), y=gain, name="model", line=dict(color=charts.ORANGE, width=3), fill="tozeroy", fillcolor="rgba(244,114,48,.12)"),
                        go.Scatter(x=[0, 1], y=[0, 1], name="random", line=dict(dash="dash", color=charts.GREY))])
        gf.update_xaxes(title="share of employees reviewed (riskiest first)", tickformat=".0%"); gf.update_yaxes(title="share of leavers caught", tickformat=".0%")
        a, b = st.columns(2)
        a.plotly_chart(charts.finish(c, 380, "Calibration (out-of-fold)"), width="stretch")
        b.plotly_chart(charts.finish(gf, 380, "Cumulative gain"), width="stretch")
        top = gain.iloc[int(len(s) * .2)]
        style.sowhat(f"Reviewing the riskiest 20% of employees catches <b>{top:.0%}</b> of all leavers. Probabilities matter because the optimizer multiplies them by dollars.")
    with t3:
        num = df.select_dtypes("number").drop(columns=[c for c in df.columns if c.startswith(("risk", "net_gain", "cost__", "Attrition", "EmployeeNumber", "DailyRate", "HourlyRate", "MonthlyRate"))], errors="ignore")
        r = num.corrwith(df.risk).dropna().sort_values()
        r = pd.concat([r.head(8), r.tail(8)])
        f = go.Figure(go.Bar(x=r.values, y=r.index, orientation="h", marker_color=[charts.ORANGE if v > 0 else charts.BLUE for v in r.values]))
        st.plotly_chart(charts.finish(f, 460, "Correlation with predicted risk (association, not causation)"), width="stretch")
    with t4:
        st.markdown("Age, gender and marital status were **not** model inputs. The notebook audits who the optimal plan selects, by group (`fairness_audit.csv`).")
        fa = data.need(data.csv("fairness_audit.csv"), "fairness_audit.csv")
        rt = data.csv("fairness_selection_rate_ratios.csv")
        attr = st.selectbox("Audit by", fa.Attribute.unique().tolist(), index=1 if "AgeBand" in fa.Attribute.values else 0)
        g = fa[fa.Attribute == attr]
        f = go.Figure([go.Bar(x=g.Group, y=g.SelectionRate, name="selected by the plan", marker_color=[charts.ORANGE if r < .8 * g.SelectionRate.max() else charts.BLUE for r in g.SelectionRate],
                              text=[f"{r:.1%}" for r in g.SelectionRate], textposition="outside"),
                       go.Scatter(x=g.Group, y=g.ObservedAttritionRate, name="observed attrition", mode="lines+markers", line=dict(color=charts.AQUA, width=3))])
        f.update_yaxes(tickformat=".0%", title="share of group")
        st.plotly_chart(charts.finish(f, 380, f"Selection rate vs observed attrition by {attr}"), width="stretch")
        if rt is not None:
            rt = rt.assign(**{"passes four-fifths rule (ratio >= 0.8)": rt.SelectionRateRatio >= .8}).round(3)
            st.dataframe(rt, width="stretch", hide_index=True)
        zero = fa[(fa.SelectedEmployees == 0)]
        names = ", ".join(f"{a} {b}" for a, b in zip(zero.Attribute, zero.Group))
        style.sowhat(f"Groups the plan gives nothing to: <b>{names or 'none'}</b>. They have the highest risk but the lowest salaries, so keeping them is worth less in dollars. This is an efficiency versus equity decision for leadership.")
render()
