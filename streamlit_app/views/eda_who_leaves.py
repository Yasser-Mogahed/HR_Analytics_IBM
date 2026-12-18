import pandas as pd, plotly.express as px, plotly.graph_objects as go, streamlit as st
from utils import data, style, charts

def render():
    style.hero("Who leaves?", "Pick any variable to see which groups sit above the company attrition rate.")
    df = data.need(data.employees(), "employees_scored.csv")
    avg = df.Attrition_flag.mean()
    cats = ["OverTime", "BusinessTravel", "MaritalStatus", "StockOptionLevel", "JobLevel", "Department", "JobRole", "TenureBand", "IncomeBand", "PromoBand",
            "WorkLifeBalance", "JobInvolvement", "EducationField", "DistanceBand"]
    cats = [c for c in cats if c in df.columns]
    c1, c2 = st.columns([1, 3])
    with c1:
        v = st.selectbox("Segment by", cats)
        st.metric("Company attrition", f"{avg:.1%}", f"{int(df.Attrition_flag.sum())} of {len(df):,} left", delta_color="off")
    g = df.groupby(v).Attrition_flag.agg(rate="mean", n="size")
    g = g.sort_values("rate") if v == "JobRole" else g
    with c2:
        st.plotly_chart(charts.rate_bars(g, avg, f"Attrition rate by {v}", horizontal=v == "JobRole"), width="stretch")
    top = g.rate.idxmax()
    style.sowhat(f"Highest rate: <b>{top}</b> at {g.rate.max():.0%} (n={int(g.loc[top, 'n'])}), against {avg:.1%} company-wide.")
    a, b = st.columns(2)
    with a:
        h = df.pivot_table(index="JobLevel", columns="OverTime", values="Attrition_flag", aggfunc="mean")
        fig = px.imshow(h, text_auto=".0%", color_continuous_scale=["#14305f", "#3b8bf0", "#f47230"], aspect="auto", labels=dict(color="attrition"))
        st.plotly_chart(charts.finish(fig, 380, "Overtime stacks on top of low job level"), width="stretch")
    with b:
        s = df.groupby(["Department", "JobRole"]).Attrition_flag.agg(rate="mean", n="size").reset_index()
        fig = px.sunburst(s, path=["Department", "JobRole"], values="n", color="rate", color_continuous_scale=["#14305f", "#3b8bf0", "#f47230"])
        st.plotly_chart(charts.finish(fig, 380, "Headcount by role, coloured by attrition"), width="stretch")
    num = st.selectbox("Compare leavers and stayers on", ["MonthlyIncome", "YearsAtCompany", "TotalWorkingYears", "DistanceFromHome", "Age", "YearsSinceLastPromotion"])
    fig = go.Figure()
    for flag, name, col in [(0, "Stayed", charts.GREY), (1, "Left", charts.ORANGE)]:
        fig.add_histogram(x=df.loc[df.Attrition_flag == flag, num], name=name, marker_color=col, opacity=.7, histnorm="probability density", nbinsx=30)
    fig.update_layout(barmode="overlay")
    st.plotly_chart(charts.finish(fig, 340), width="stretch")
    style.sowhat(f"Leavers earn less and have shorter tenure: median {num} is {df.loc[df.Attrition_flag==1, num].median():,.0f} for leavers and {df.loc[df.Attrition_flag==0, num].median():,.0f} for stayers.")
render()
