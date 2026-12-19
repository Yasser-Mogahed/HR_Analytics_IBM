import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from ui import kit
from utils import charts, data, model

METRICS = {"pr_auc": ("PR-AUC", "higher is better · the right metric for a 16% minority class"), "roc_auc": ("ROC-AUC", "higher is better · ranking quality"),
           "recall_top20": ("Recall in the riskiest 20%", "higher is better · share of leavers caught"), "lift_top10": ("Lift in the riskiest 10%", "higher is better · x times the average rate"),
           "brier": ("Brier score", "LOWER is better · probability accuracy"), "log_loss": ("Log loss", "LOWER is better · probability quality")}


def pretty(name):
    for c in model.CAT_FEATS:
        if name.startswith(c + "_"):
            return f"{model.FRIENDLY[c]}: {name[len(c) + 1:]}"
    return model.FRIENDLY.get(name, name)


def render():
    kit.header("STEP 03 · PREDICT", "activity", "The risk engine",
               "A calibrated logistic regression gives every employee a probability of leaving. It was picked over three tree-based models on PR-AUC, and calibrated so the optimizer can safely multiply probabilities by dollars.", "Predictive model")
    mc, df = data.csv("model_comparison.csv", index_col=0), data.employees()
    lr = mc.loc["Logistic regression"]; base = mc.loc["Baseline (no skill)"]
    s = df.sort_values("risk", ascending=False).reset_index(drop=True)
    kit.kpis([
        dict(label="ROC-AUC (5×3 cross-validation)", value=f"{lr.roc_auc:.3f}", icon="activity", tone="violet", hint="0.5 = coin flip, 1 = perfect"),
        dict(label="PR-AUC", value=f"{lr.pr_auc:.3f}", icon="target", tone="blue", delta=f"no-skill = {base.pr_auc:.2f}", hint="Judged on the minority class"),
        dict(label="Leavers caught in the riskiest 20%", value=f"{lr.recall_top20:.0%}", icon="users", tone="aqua", hint=f"A random 20% would catch {base.recall_top20:.0%}"),
        dict(label="Lift in the riskiest 10%", value=f"{lr.lift_top10:.1f}x", icon="trend", tone="amber", hint="Leaver rate vs the company average"),
        dict(label="Brier score", value=f"{lr.brier:.3f}", icon="gauge", tone="coral", hint=f"no-skill {base.brier:.3f} · lower is better"),
    ])
    t1, t2, t3, t4 = st.tabs(["Model leaderboard", "Calibration and lift", "What drives risk", "Choose who to review"])

    with t1:
        c1, c2 = st.columns([3, 2], gap="large")
        with c2:
            met = st.radio("Metric", list(METRICS), format_func=lambda k: METRICS[k][0])
            st.caption(METRICS[met][1])
            kit.card("Why logistic regression?", f"It scores <b>{lr.pr_auc:.3f}</b> PR-AUC, the best of four. Tree models were not clearly better, so the <b>parsimony rule</b> favours the simpler, explainable model. "
                     "Its odds ratios can be read by HR, and its probabilities stay smooth when we test what-if actions.", "award", "aqua")
        with c1:
            lower = met in ("brier", "log_loss")
            best = mc[met].idxmin() if lower else mc[met].idxmax()
            m = mc[met].sort_values(ascending=not lower)
            fig = go.Figure(go.Bar(x=m.values, y=m.index, orientation="h", marker_color=[charts.BLUE if i == best else ("#4a628f" if "Baseline" not in i else "#2a3a5c") for i in m.index],
                                   text=[f"{v:.3f}" if met not in ("recall_top20",) else f"{v:.0%}" for v in m.values], textposition="outside", cliponaxis=False))
            st.plotly_chart(charts.finish(fig, 360, f"{METRICS[met][0]} by model", "cross-validated, 5 folds × 3 repeats"), width="stretch")
        st.dataframe(mc.rename_axis("model").round(3), width="stretch")

    with t2:
        d = df.assign(bin=pd.qcut(df.risk, 10, duplicates="drop")).groupby("bin", observed=True).agg(p=("risk", "mean"), o=("Attrition_flag", "mean"), n=("risk", "size")).reset_index(drop=True)
        cal = go.Figure([go.Scatter(x=[0, d.p.max() * 1.05], y=[0, d.p.max() * 1.05], name="perfect calibration", line=dict(dash="dash", color=charts.GREY)),
                         go.Scatter(x=d.p, y=d.o, mode="lines+markers", name="model (deciles)", line=dict(color=charts.BLUE, width=3), marker=dict(size=10, color=charts.CORAL))])
        cal.update_xaxes(title="predicted risk", tickformat=".0%"); cal.update_yaxes(title="observed attrition", tickformat=".0%")
        gain = s.Attrition_flag.cumsum() / s.Attrition_flag.sum()
        a, b = st.columns(2, gap="large")
        a.plotly_chart(charts.finish(cal, 400, "Calibration (out-of-fold)", "when the model says 30%, about 30% really leave"), width="stretch")
        x = np.arange(1, len(s) + 1) / len(s)
        gf = go.Figure([go.Scatter(x=x, y=gain, name="model", line=dict(color=charts.CORAL, width=3), fill="tozeroy", fillcolor="rgba(255,122,69,.12)"),
                        go.Scatter(x=[0, 1], y=[0, 1], name="random", line=dict(dash="dash", color=charts.GREY))])
        gf.update_xaxes(title="share of employees reviewed (riskiest first)", tickformat=".0%"); gf.update_yaxes(title="share of leavers caught", tickformat=".0%")
        b.plotly_chart(charts.finish(gf, 400, "Cumulative gain", "the steeper the curve, the better the targeting"), width="stretch")
        order = d.sort_values("p").reset_index(drop=True)
        fig2 = go.Figure(go.Bar(x=[f"D{i + 1}" for i in order.index], y=order.o, marker_color=[charts.CORAL if v > df.Attrition_flag.mean() else "#4a628f" for v in order.o], text=[f"{v:.0%}" for v in order.o], textposition="outside", cliponaxis=False))
        fig2.add_hline(y=df.Attrition_flag.mean(), line_dash="dash", line_color="#e8eefc", opacity=.6, annotation_text="company rate", annotation_position="top left")
        fig2.update_yaxes(tickformat=".0%", range=[0, order.o.max() * 1.25]); fig2.update_xaxes(title="risk decile (D10 = riskiest)")
        c, e = st.columns(2, gap="large")
        c.plotly_chart(charts.finish(fig2, 380, "Observed attrition by risk decile"), width="stretch")
        seg = df.groupby("risk_segment").agg(n=("risk", "size"), obs=("Attrition_flag", "mean"), pred=("risk", "mean"))
        seg = seg.reindex(["Low (<10%)", "Moderate (10-25%)", "High (25-50%)", "Very high (>50%)"])
        xl = [f"{i}<br><span style='font-size:11px'>n={int(n)}</span>" for i, n in zip(seg.index, seg.n)]
        fig3 = go.Figure([go.Bar(x=xl, y=seg.pred, name="predicted", marker_color=charts.BLUE), go.Bar(x=xl, y=seg.obs, name="observed", marker_color=charts.CORAL)])
        fig3.update_layout(barmode="group"); fig3.update_yaxes(tickformat=".0%")
        e.plotly_chart(charts.finish(fig3, 380, "Risk segments: predicted vs observed", "the model's probabilities match what really happened"), width="stretch")
        top = gain.iloc[int(len(s) * .2) - 1]
        kit.insight(f"Reviewing the riskiest 20% of employees catches <b>{top:.0%}</b> of all leavers. The probabilities are honest, so the optimizer can multiply them by dollars.", "aqua", "target", "Why calibration matters")

    with t3:
        co = model.odds_table()
        if co is None:
            st.info("The saved model does not expose coefficients.")
        else:
            co = co.sort_values()
            sel = pd.concat([co.head(9), co.tail(9)])
            names = [pretty(i) for i in sel.index]
            fig = go.Figure(go.Bar(x=np.exp(sel.values) - 1, y=names, orientation="h", marker_color=[charts.BLUE if v < 0 else charts.CORAL for v in sel.values],
                                   text=[f"{np.exp(v) - 1:+.0%}" for v in sel.values], textposition="outside", cliponaxis=False))
            fig.add_vline(x=0, line_color="#e8eefc", opacity=.6); fig.update_xaxes(tickformat=".0%", title="change in the odds of leaving")
            p, q = st.columns([3, 2], gap="large")
            p.plotly_chart(charts.finish(fig, 560, "What raises and lowers the odds of leaving", "per +1 standard deviation (numbers) or when the category applies · blue lowers risk, orange raises it"), width="stretch")
            with q:
                kit.card("How to read it", "Each bar is the change in the <b>odds of leaving</b> when that input rises by one standard deviation (for numbers) or when the category applies, holding everything else equal.", "info", "violet")
                st.write("")
                kit.card("Associations, not proof", "These weights come from a correlational model. They show what the model uses, not what would happen if HR changed it. "
                         "That gap is exactly why the project assumes only <b>50%</b> of each predicted risk drop is real.", "alert", "amber")
                st.write("")
                kit.card("Protected attributes", "<b>Age, gender and marital status are not inputs</b>, so the model cannot use them directly. They are audited later on the Fairness page.", "lock", "aqua")

    with t4:
        st.markdown("Move the slider to decide how many people HR can review each quarter. The chart shows what you catch and how many reviews are wasted.")
        frac = st.slider("Review the riskiest ... % of employees", 5, 60, 20, 5, key="rev") / 100
        k = int(np.ceil(frac * len(s)))
        tp = int(s.Attrition_flag.iloc[:k].sum()); L = int(s.Attrition_flag.sum())
        prec, rec = tp / k, tp / L
        kit.kpis([dict(label="People reviewed", value=f"{k:,}", icon="users", tone="blue"), dict(label="Leavers among them", value=f"{tp}", icon="exit", tone="coral", hint=f"of {L} leavers in total"),
                  dict(label="Recall (leavers caught)", value=f"{rec:.0%}", icon="target", tone="aqua"), dict(label="Precision (reviews that matter)", value=f"{prec:.0%}", icon="check", tone="violet", hint=f"company rate {L / len(s):.0%}"),
                  dict(label="Reviews with no leaver", value=f"{k - tp}", icon="clock", tone="amber", hint="the cost of casting a wide net")])
        ks = np.arange(1, len(s) + 1); cum = s.Attrition_flag.cumsum().values
        fig = go.Figure([go.Scatter(x=ks / len(s), y=cum / L, name="recall", line=dict(color=charts.AQUA, width=3)), go.Scatter(x=ks / len(s), y=cum / ks, name="precision", line=dict(color=charts.VIOLET, width=3))])
        fig.add_vline(x=frac, line_dash="dot", line_color=charts.CORAL, annotation_text=f"review {frac:.0%}")
        fig.update_xaxes(title="share of employees reviewed", tickformat=".0%"); fig.update_yaxes(tickformat=".0%", range=[0, 1.02])
        st.plotly_chart(charts.finish(fig, 400, "The review trade-off", "reviewing more people catches more leavers but wastes more reviews"), width="stretch")
    kit.next_step("views/risk_simulator.py", "Continue: try the risk simulator", "Build any employee profile and watch the model score it, explain it and test each action.")
    kit.footer()


render()
