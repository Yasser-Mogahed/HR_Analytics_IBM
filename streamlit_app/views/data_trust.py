import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from ui import kit
from utils import charts, data, style

STATUS_COL = {"Pass": charts.AQUA, "Resolved": charts.BLUE, "Accepted": charts.AMBER, "Issue": charts.CORAL, "N/A": "#5d7099"}


def render():
    kit.header("STEP 01 · UNDERSTAND", "shield", "Can we trust the data?",
               "Every check is logged with its finding and the action taken. No row was removed and no value was edited: every change is additive, so the raw file stays intact.", "Data trust")
    df = data.employees()
    log = data.csv("data_quality_log.csv", keep_default_na=False)
    dic = data.csv("data_dictionary.csv", keep_default_na=False)
    vc = log.status.value_counts()
    ok = int(sum(vc.get(s, 0) for s in ("Pass", "Resolved", "Accepted")))
    kit.kpis([
        dict(label="Employees (rows)", value=f"{len(df):,}", icon="users", tone="blue", hint="Single flat table, EmployeeNumber is unique"),
        dict(label="Columns in the source", value=f"{len(dic)}", icon="database", tone="violet", hint=f"{(dic.role == 'feature').sum()} features · 1 target · 1 id · {(dic.role == 'constant').sum()} constants"),
        dict(label="Missing cells", value=f"{int(dic.n_missing.sum())}", icon="check", tone="aqua", hint="Across every column"),
        dict(label="Checks passed, resolved or accepted", value=f"{ok} of {len(log)}", icon="shield", tone="aqua", hint=f"{int(vc.get('Issue', 0))} issues documented and handled"),
        dict(label="Leavers in the target", value=f"{df.Attrition_flag.mean():.1%}", icon="exit", tone="coral", hint=f"{int(df.Attrition_flag.sum())} of {len(df):,} people"),
    ])

    a, b = st.columns([2, 3], gap="large")
    with a:
        order = [s for s in STATUS_COL if s in vc.index]
        st.plotly_chart(charts.donut(order, [int(vc[s]) for s in order], [STATUS_COL[s] for s in order], f"{ok}/{len(log)}", 360, "Outcome of the quality checks"), width="stretch")
    with b:
        g = log.groupby(["dimension", "status"]).size().reset_index(name="n")
        dims = log.dimension.value_counts().index.tolist()
        fig = px.bar(g, y="dimension", x="n", color="status", orientation="h", color_discrete_map=STATUS_COL, category_orders={"dimension": dims[::-1]})
        fig.update_xaxes(title="checks", dtick=1); fig.update_yaxes(title=None); fig.update_layout(legend_title=None)
        st.plotly_chart(charts.finish(fig, 360, "Checks by quality dimension", "Completeness, uniqueness, validity, consistency, plausibility, integrity and bias"), width="stretch")

    kit.section("The two issues that were flagged", "Both were found by the checks, documented, and resolved without touching the raw data.", "alert")
    iss = log[log.status == "Issue"]
    c1, c2 = st.columns(2, gap="large")
    with c1:
        kit.card("Three columns never vary", "<b>EmployeeCount, Over18, StandardHours</b> hold one value for everyone, so they carry zero information. They are excluded from the analysis but kept in the raw file.", "layers", "amber",
                 iss.iloc[0].action if len(iss) else None)
    with c2:
        corr = df[["MonthlyIncome", "HourlyRate", "DailyRate", "MonthlyRate"]].corr().MonthlyIncome
        kit.card("Hourly, daily and monthly rates do not match income",
                 f"If they were consistent they would move with <b>MonthlyIncome</b>. Their correlations with it are <b>{corr['HourlyRate']:.2f}</b> (hourly), <b>{corr['DailyRate']:.2f}</b> (daily) and <b>{corr['MonthlyRate']:.2f}</b> (monthly rate). "
                 "So only <b>MonthlyIncome</b>, which rises cleanly with job level, is used for pay.", "alert", "coral", "Unresolved in the source file, so the unreliable columns are excluded from the model.")
    s = df.sample(500, random_state=1)
    f1 = go.Figure(go.Scatter(x=s.MonthlyIncome, y=s.HourlyRate * 160, mode="markers", marker=dict(color=charts.CORAL, size=7, opacity=.65), name="hourly rate × 160 hours"))
    f2 = go.Figure(go.Scatter(x=s.MonthlyIncome, y=s.JobLevel, mode="markers", marker=dict(color=charts.AQUA, size=7, opacity=.65), name="job level"))
    f1.update_xaxes(title="MonthlyIncome ($)"); f1.update_yaxes(title="HourlyRate × 160 ($)"); f2.update_xaxes(title="MonthlyIncome ($)"); f2.update_yaxes(title="JobLevel", dtick=1)
    x, y = st.columns(2, gap="large")
    x.plotly_chart(charts.finish(f1, 340, "Hourly rate does not explain income", f"correlation {corr['HourlyRate']:.2f}: no relationship"), width="stretch")
    y.plotly_chart(charts.finish(f2, 340, "Job level does explain income", f"correlation {df.JobLevel.corr(df.MonthlyIncome):.2f}: income is reliable"), width="stretch")

    kit.section("Class balance shapes how we measure the model", None, "scale")
    r = df.Attrition_flag.mean()
    p, q = st.columns([2, 3], gap="large")
    with p:
        fig = go.Figure(go.Bar(x=["Stayed", "Left"], y=[1 - r, r], marker_color=[charts.BLUE, charts.CORAL], text=[f"{1 - r:.1%}", f"{r:.1%}"], textposition="outside"))
        fig.update_yaxes(tickformat=".0%", range=[0, 1.05])
        st.plotly_chart(charts.finish(fig, 300, "Target balance"), width="stretch")
    with q:
        kit.insight(f"Only <b>{r:.1%}</b> of employees left. A model that always says 'stays' would be right {1 - r:.1%} of the time and useless. So we use <b>stratified cross-validation</b> and judge models on "
                    f"<b>PR-AUC</b> (a no-skill model scores {r:.2f}) and <b>lift</b>, not accuracy.", "violet", "target", "Consequence")
        kit.insight("The data is fit for analysis. Unusual values such as senior salaries and long tenures were judged plausible and kept; <b>Gender, Age and MaritalStatus are never model inputs</b> and are used only to audit fairness.", "aqua", "shield", "Decision")

    kit.section("Explore the evidence", None, "search")
    t1, t2 = st.tabs(["Quality log", "Data dictionary"])
    with t1:
        c1, c2, c3 = st.columns([1, 1, 1.4])
        stt = c1.multiselect("Status", sorted(log.status.unique()), default=sorted(log.status.unique()))
        dm = c2.multiselect("Dimension", sorted(log.dimension.unique()), default=sorted(log.dimension.unique()))
        q = c3.text_input("Search the log", placeholder="e.g. income, duplicate, bias")
        v = log[log.status.isin(stt) & log.dimension.isin(dm)]
        if q:
            v = v[v.apply(lambda r: q.lower() in " ".join(map(str, r.values)).lower(), axis=1)]
        st.caption(f"{len(v)} of {len(log)} checks shown")
        st.dataframe(v, width="stretch", hide_index=True, column_config={"id": st.column_config.NumberColumn("#", width="small"), "finding": st.column_config.TextColumn(width="large"), "action": st.column_config.TextColumn(width="large")})
    with t2:
        role = st.pills("Role", ["all"] + sorted(dic.role.unique()), default="all")
        d = dic if role == "all" else dic[dic.role == role]
        col = st.selectbox("Column", d.column.tolist(), index=0)
        row = dic[dic.column == col].iloc[0]
        kit.chips([kit.chip(f"role: {row.role}", "violet"), kit.chip(f"type: {row.dtype}", "blue"), kit.chip(f"{row.n_unique} unique values", "aqua"), kit.chip(f"{row.n_missing} missing", "aqua")])
        st.markdown(f"**{row.description}**  \nScale: {row.unit_or_scale}")
        if col in df.columns and col not in ("Attrition",):
            if df[col].dtype.kind in "if" and df[col].nunique() > 8:
                fig = go.Figure()
                for flag, nm, colr in [(0, "Stayed", charts.BLUE), (1, "Left", charts.CORAL)]:
                    fig.add_histogram(x=df.loc[df.Attrition_flag == flag, col], name=nm, marker_color=colr, opacity=.7, histnorm="percent", nbinsx=30)
                fig.update_layout(barmode="overlay")
                st.plotly_chart(charts.finish(fig, 320, f"{col}: leavers vs stayers"), width="stretch")
            else:
                gg = df.groupby(col).Attrition_flag.agg(rate="mean", n="size")
                st.plotly_chart(charts.rate_bars(gg, r, f"Attrition rate by {col}"), width="stretch")
        st.dataframe(dic, width="stretch", hide_index=True)
    kit.next_step("views/eda_who_leaves.py", "Continue: who leaves?", "The data is trustworthy. Now let's find out who actually leaves.")
    kit.footer()


render()
