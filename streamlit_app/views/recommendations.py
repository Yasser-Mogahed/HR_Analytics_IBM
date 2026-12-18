import streamlit as st
from components import badges
from utils import data, style, charts

def render():
    style.hero("Recommendations", "What HR should do on Monday, and what we still do not know.")
    k = data.js("kpis.json") or {}; plan = data.csv("retention_plan.csv"); sc = data.csv("strategy_comparison.csv", index_col=0)
    c = st.columns(4)
    c[0].metric("Net savings", charts.usd(k.get("net savings ($)", 0))); c[1].metric("ROI", f"{k.get('ROI', 0):.2f}x")
    c[2].metric("Employees supported", int(k.get("employees supported", 0))); c[3].metric("Leavers prevented", f"{k.get('leavers prevented', 0):.1f}")
    left, right = st.columns(2)
    with left:
        st.markdown("<div class='card'><h4>Do this</h4><ol><li>Fund the targeted plan, not a blanket raise.</li><li>Start with overtime relief for high-risk staff who work overtime.</li><li>Pilot first: measure what each action really changes.</li><li>Re-run the model each quarter.</li></ol></div>", unsafe_allow_html=True)
    with right:
        st.markdown("<div class='card'><h4>Decide this</h4><p>The plan gives nothing to employees aged 18 to 25 or to the lowest income quintile, because low salaries make them cheap to replace. Leadership must choose how much expected savings to trade for fairness. The Scenarios page prices that trade-off.</p></div>", unsafe_allow_html=True)
    if sc is not None:
        row = sc.loc['Blanket raise', 'net savings ($)']
        style.sowhat(f"A blanket raise at the same budget would turn a profit of {charts.usd(k.get('net savings ($)', 0))} into {charts.usd(row)}.")
    if plan is not None:
        st.markdown("**Plan by action**")
        t = plan.groupby("action").agg(employees=("EmployeeNumber", "count"), cost=("cost", "sum"), net_gain=("net_gain", "sum")).round(0)
        st.dataframe(t, width="stretch")
        st.download_button("Download retention_plan.csv", plan.to_csv(index=False), "retention_plan.csv", "text/csv")
    st.markdown("### Limitations")
    badges.assumption("Treat dollar figures as estimates")
    st.markdown("- The dataset is synthetic IBM data, so real-world results will differ.\n- Replacement cost (50% of salary), action effectiveness (50%) and action costs are assumptions.\n- The what-if risk drops come from a correlational model, not an experiment.\n- Missing data that would help: exit reasons, manager changes, performance trends and market pay.")
render()
