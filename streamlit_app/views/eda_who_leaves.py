import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from scipy import stats
from ui import kit
from utils import charts, data

CATS = ["OverTime", "BusinessTravel", "MaritalStatus", "StockOptionLevel", "JobLevel", "Department", "JobRole", "TenureBand", "IncomeBand", "PromoBand", "AgeBand",
        "WorkLifeBalance", "JobInvolvement", "JobSatisfaction", "EnvironmentSatisfaction", "EducationField", "DistanceBand", "Gender"]
NUMS = ["MonthlyIncome", "YearsAtCompany", "TotalWorkingYears", "Age", "DistanceFromHome", "YearsSinceLastPromotion", "YearsInCurrentRole", "YearsWithCurrManager"]
ORDERS = {"TenureBand": ["0-1 yr", "2-3 yrs", "4-5 yrs", "6-10 yrs", "11+ yrs"], "PromoBand": ["This year", "1-2 yrs", "3-5 yrs", "6+ yrs"], "AgeBand": ["18-25", "26-35", "36-45", "46-60"],
          "DistanceBand": ["1-5", "6-10", "11-20", "21+"], "IncomeBand": ["Q1 lowest", "Q2", "Q3", "Q4", "Q5 highest"]}


@st.cache_data(show_spinner=False)
def effects(df):
    cat_cols = ["BusinessTravel", "Department", "EducationField", "Gender", "JobRole", "MaritalStatus", "OverTime", "StockOptionLevel", "JobLevel", "JobSatisfaction", "EnvironmentSatisfaction",
                "WorkLifeBalance", "JobInvolvement", "RelationshipSatisfaction", "PerformanceRating", "Education"]
    num_cols = ["Age", "DailyRate", "DistanceFromHome", "HourlyRate", "MonthlyIncome", "MonthlyRate", "NumCompaniesWorked", "PercentSalaryHike", "TotalWorkingYears", "TrainingTimesLastYear",
                "YearsAtCompany", "YearsInCurrentRole", "YearsSinceLastPromotion", "YearsWithCurrManager"]
    rows = []
    for c in cat_cols:
        ct = pd.crosstab(df[c], df.Attrition_flag)
        chi2, p, _, _ = stats.chi2_contingency(ct)
        rows.append((c, "categorical", np.sqrt(chi2 / (len(df) * (min(ct.shape) - 1))), p))
    for c in num_cols:
        a, b = df.loc[df.Attrition_flag == 1, c], df.loc[df.Attrition_flag == 0, c]
        u, p = stats.mannwhitneyu(a, b, alternative="two-sided")
        rows.append((c, "numeric", abs(2 * u / (len(a) * len(b)) - 1), p))
    e = pd.DataFrame(rows, columns=["variable", "type", "effect", "p"])
    e["p_bonf"] = (e.p * len(e)).clip(upper=1)
    e["significant"] = e.p_bonf < 0.05
    return e.sort_values("effect", ascending=False).reset_index(drop=True)


def render():
    kit.header("STEP 01 · UNDERSTAND", "search", "Who leaves?",
               "Filter the workforce, pick any variable, and see which groups sit above the company attrition rate. Everything below recalculates from your filters.", "Attrition patterns")
    full = data.employees()
    with st.container(border=True):
        st.markdown("**Filters**")
        f1, f2, f3, f4 = st.columns([1.3, 1.3, 1, 1])
        dep = f1.multiselect("Department", sorted(full.Department.unique()), placeholder="All departments") or sorted(full.Department.unique())
        role = f2.multiselect("Job role", sorted(full.JobRole.unique()), placeholder="All roles") or sorted(full.JobRole.unique())
        ot = f3.segmented_control("Overtime", ["All", "Yes", "No"], default="All")
        ten = f4.slider("Years at company", 0, int(full.YearsAtCompany.max()), (0, int(full.YearsAtCompany.max())))
    df = full[full.Department.isin(dep) & full.JobRole.isin(role) & full.YearsAtCompany.between(*ten)]
    if ot in ("Yes", "No"):
        df = df[df.OverTime == ot]
    if len(df) < 30:
        st.warning("Fewer than 30 employees match these filters. Widen them to see reliable rates."); st.stop()
    avg_full, avg = full.Attrition_flag.mean(), df.Attrition_flag.mean()
    lv, st_ = df[df.Attrition_flag == 1], df[df.Attrition_flag == 0]
    kit.kpis([
        dict(label="Employees in view", value=f"{len(df):,}", icon="users", tone="blue", hint=f"{len(df) / len(full):.0%} of the workforce"),
        dict(label="Leavers", value=f"{len(lv):,}", icon="exit", tone="coral"),
        dict(label="Attrition rate", value=f"{avg:.1%}", icon="gauge", tone="coral" if avg > avg_full else "aqua", delta=f"{(avg - avg_full) * 100:+.1f} pts vs company", delta_tone="down" if avg > avg_full else "up"),
        dict(label="Median income: leavers vs stayers", value=f"${lv.MonthlyIncome.median():,.0f} vs ${st_.MonthlyIncome.median():,.0f}", icon="wallet", tone="violet", hint="monthly"),
        dict(label="Median tenure: leavers vs stayers", value=f"{lv.YearsAtCompany.median():.0f} vs {st_.YearsAtCompany.median():.0f} yrs", icon="clock", tone="amber"),
    ])

    kit.section("Segment explorer", "Orange bars are above the company rate. Sample sizes are printed on every bar.", "chart")
    c1, c2 = st.columns([1, 3], gap="large")
    with c1:
        v = st.selectbox("Segment by", [c for c in CATS if c in df.columns])
        minn = st.slider("Hide groups smaller than", 1, 60, 10)
        st.markdown("")
        kit.chips([kit.chip(f"company {avg_full:.1%}", "blue"), kit.chip(f"in view {avg:.1%}", "coral" if avg > avg_full else "aqua")])
    g = df.groupby(v).Attrition_flag.agg(rate="mean", n="size")
    g = g[g.n >= minn]
    if v in ORDERS:
        g = g.reindex([x for x in ORDERS[v] if x in g.index])
    elif v in ("JobRole",):
        g = g.sort_values("rate")
    if g.empty:
        st.info("No group is large enough. Lower the minimum size."); st.stop()
    with c2:
        st.plotly_chart(charts.rate_bars(g, avg, f"Attrition rate by {v}", horizontal=v in ("JobRole", "EducationField", "Department")), width="stretch")
    top = g.rate.idxmax(); low = g.rate.idxmin()
    kit.insight(f"Highest: <b>{top}</b> at <b>{g.rate.max():.0%}</b> (n={int(g.loc[top, 'n'])}), which is {g.rate.max() / avg:.1f}x the rate in view. Lowest: <b>{low}</b> at {g.rate.min():.0%}.", "coral", "alert", "Reading")

    kit.section("Where risks combine", "Pick two variables to see how they stack. Cells with fewer than 15 people are hidden.", "layers")
    h1, h2, h3 = st.columns(3)
    rv = h1.selectbox("Rows", ["JobLevel", "Department", "TenureBand", "IncomeBand", "MaritalStatus", "JobRole"], index=0)
    cv = h2.selectbox("Columns", ["OverTime", "BusinessTravel", "StockOptionLevel", "WorkLifeBalance", "Department", "MaritalStatus"], index=0)
    mn = h3.slider("Minimum people per cell", 5, 40, 15)
    if rv == cv:
        st.info("Choose two different variables."); st.stop()
    pt = df.pivot_table(index=rv, columns=cv, values="Attrition_flag", aggfunc="mean")
    cnt = df.pivot_table(index=rv, columns=cv, values="Attrition_flag", aggfunc="size")
    pt = pt.where(cnt >= mn)
    if rv in ORDERS: pt = pt.reindex([x for x in ORDERS[rv] if x in pt.index])
    txt = pt.map(lambda x: "" if pd.isna(x) else f"{x:.0%}") + "<br><sub>n=" + cnt.reindex(index=pt.index, columns=pt.columns).fillna(0).astype(int).astype(str) + "</sub>"
    fig = go.Figure(go.Heatmap(z=pt.values, x=pt.columns.astype(str), y=pt.index.astype(str), text=txt.values, texttemplate="%{text}", textfont=dict(size=14), colorscale=charts.RISK_SCALE, zmin=0, zmax=max(.5, np.nanmax(pt.values) if np.isfinite(pt.values).any() else .5),
                               colorbar=dict(title="attrition", tickformat=".0%"), xgap=4, ygap=4, hoverongaps=False))
    st.plotly_chart(charts.finish(fig, 420, f"Attrition rate: {rv} × {cv}"), width="stretch")

    kit.section("Which variables matter most?", "Effect size with Bonferroni-corrected significance (same tests as the notebook, on the full workforce).", "award")
    ef = effects(full)
    nsig = int(ef.significant.sum())
    top15 = ef.head(15).iloc[::-1]
    fig = go.Figure(go.Bar(x=top15.effect, y=top15.variable, orientation="h", marker_color=[charts.BLUE if s else "#4a628f" for s in top15.significant], text=[f"{e:.2f}" for e in top15.effect], textposition="outside", cliponaxis=False,
                           customdata=np.stack([top15.type, top15.p_bonf], axis=1), hovertemplate="%{y}<br>effect %{x:.3f}<br>%{customdata[0]} test · adj. p=%{customdata[1]:.4f}<extra></extra>"))
    fig.update_xaxes(title="effect size (0 = none, 1 = perfect)", range=[0, top15.effect.max() * 1.18])
    d1, d2 = st.columns([3, 2], gap="large")
    d1.plotly_chart(charts.finish(fig, 520, "Strength of association with attrition", "blue = significant after Bonferroni correction"), width="stretch")
    with d2:
        kit.card("Reading the chart", f"<b>{nsig} of {len(ef)}</b> variables are significant after correction. <b>Tenure, income, age and career length</b> lead, followed by <b>overtime, job role, job level and stock options</b>. "
                 "Effect size tells us how strong a link is; it does not prove cause, which is why the optimizer later uses a model and what-if tests.", "info", "violet")
        st.write("")
        kit.card("Not significant", "Variables such as " + ", ".join(f"<b>{v}</b>" for v in ef[~ef.significant].variable.head(4)) + " do not separate leavers from stayers once we correct for testing many variables.", "check", "aqua")

    kit.section("Leavers versus stayers", None, "users")
    e1, e2 = st.columns([1, 3], gap="large")
    with e1:
        num = st.selectbox("Compare on", NUMS)
        kind = st.radio("View", ["Distribution", "Box plot"], horizontal=True)
    with e2:
        fig = go.Figure()
        if kind == "Distribution":
            for flag, nm, colr in [(0, "Stayed", charts.BLUE), (1, "Left", charts.CORAL)]:
                fig.add_histogram(x=df.loc[df.Attrition_flag == flag, num], name=nm, marker_color=colr, opacity=.7, histnorm="percent", nbinsx=30)
            fig.update_layout(barmode="overlay"); fig.update_yaxes(title="% of group")
        else:
            for flag, nm, colr in [(0, "Stayed", charts.BLUE), (1, "Left", charts.CORAL)]:
                fig.add_box(y=df.loc[df.Attrition_flag == flag, num], name=nm, marker_color=colr, boxmean=True)
        st.plotly_chart(charts.finish(fig, 360, f"{num}: leavers vs stayers"), width="stretch")
    mL, mS = lv[num].median(), st_[num].median()
    kit.insight(f"Median {num} is <b>{mL:,.0f}</b> for leavers and <b>{mS:,.0f}</b> for stayers ({'lower' if mL < mS else 'higher'} for leavers).", "blue", "bulb", "Reading")

    kit.section("Tenure curve and job roles", None, "building")
    t1, t2 = st.columns(2, gap="large")
    ten_df = df.groupby("YearsAtCompany").Attrition_flag.agg(rate="mean", n="size").reset_index()
    ten_df = ten_df[ten_df.n >= 20]
    fig = go.Figure(go.Scatter(x=ten_df.YearsAtCompany, y=ten_df.rate, mode="lines+markers", line=dict(color=charts.BLUE, width=3, shape="spline"), marker=dict(size=ten_df.n.clip(upper=200) ** .5 * 1.1, color=charts.CORAL, line=dict(width=0)),
                             fill="tozeroy", fillcolor="rgba(77,151,255,.10)", customdata=ten_df.n, hovertemplate="%{x} years<br>%{y:.0%} left (n=%{customdata})<extra></extra>"))
    fig.update_yaxes(tickformat=".0%"); fig.update_xaxes(title="years at company")
    t1.plotly_chart(charts.finish(fig, 400, "Attrition by tenure", "bubble size = number of employees"), width="stretch")
    s = df.groupby("JobRole").Attrition_flag.agg(rate="mean", n="size").reset_index().sort_values("rate")
    avg = df.Attrition_flag.mean()
    fig = go.Figure(go.Bar(x=s.rate, y=s.JobRole, orientation="h", marker_color=[charts.CORAL if r > avg else "#4a628f" for r in s.rate],
                           text=[f"{r:.0%} · {n} people" for r, n in zip(s.rate, s.n)], textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}<br>%{x:.1%} left<extra></extra>"))
    fig.add_vline(x=avg, line_dash="dash", line_color="#e8eefc", opacity=.6, annotation_text=f"average {avg:.1%}", annotation_position="top")
    fig.update_xaxes(tickformat=".0%", range=[0, max(s.rate.max() * 1.55, avg * 1.5)], title="share who left")
    t2.plotly_chart(charts.finish(fig, 400, "Attrition rate by job role", "orange = above the company average"), width="stretch")
    ot_rate = full.groupby("OverTime").Attrition_flag.mean()
    kit.insight(f"The strongest, cheapest lever is <b>overtime</b>: <b>{ot_rate['Yes']:.1%}</b> of overtime workers leave against <b>{ot_rate['No']:.1%}</b>. Early tenure and low pay also stack on top. "
                "This is why the prescriptive plan later spends most of its slots on overtime relief.", "aqua", "target", "Take-away")
    kit.next_step("views/risk_engine.py", "Continue: score the risk", "We know who tends to leave. Next we turn the patterns into a calibrated risk score.")
    kit.footer()


render()
