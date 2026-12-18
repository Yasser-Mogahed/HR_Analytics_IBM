import streamlit as st
from components import hero_canvas, kpi_cards
from utils import data, style

def render():
    hero_canvas.render(600)
    k = data.js("kpis.json") or {}
    net = k.get("net savings ($)", 0)
    mc = data.csv("monte_carlo.csv", index_col=0)
    pw = f"{mc.iloc[0, -1]:.0%}" if mc is not None else "most"
    st.write("")
    kpi_cards.render([dict(v=1470, l="employees analysed"), dict(v=16.1, d=1, suf="%", l="left the company (237 people)"),
                      dict(v=round(net / 1000), pre="$", suf="K", l="expected net savings from the optimal plan"), dict(v=0.84, d=2, l="model ROC-AUC")])
    c1, c2 = st.columns([3, 2])
    with c1:
        st.markdown("### How the project works")
        st.caption("From a messy question about budget to a plan for each person.")
    with c2:
        st.write("")
        st.page_link("views/optimizer_lab.py", label="Open the Optimizer Lab")
    hero_canvas.timeline(250)
    st.markdown("### Where to go next")
    a, b, c = st.columns(3)
    cards = [("Who leaves?", "Overtime, missing stock options and frequent travel push attrition far above the 16.1% average.", "views/eda_who_leaves.py"),
             ("What should HR do?", "Move the budget slider and the solver re-plans who gets overtime relief, training, stock options or flexible work.", "views/optimizer_lab.py"),
             ("Is it fair and robust?", f"Nobody aged 18 to 25 or in the lowest income quintile is selected, yet the plan earns money in {pw} of simulated worlds.", "views/scenarios.py")]
    for col, (t, d, p) in zip((a, b, c), cards):
        with col:
            st.markdown(f"<div class='card'><h4>{t}</h4><p style='color:#9fb0cc'>{d}</p></div>", unsafe_allow_html=True)
            st.page_link(p, label="Open")
    st.markdown("<div class='foot'>Yasser Mogahed · BUA 305 Prescriptive Analytics · "
                "<a href='https://github.com/Yasser-Mogahed/HR_Analytics_IBM'>github.com/Yasser-Mogahed/HR_Analytics_IBM</a> · "
                "Costs, effectiveness and replacement cost are assumptions, not observed data.</div>", unsafe_allow_html=True)
render()
