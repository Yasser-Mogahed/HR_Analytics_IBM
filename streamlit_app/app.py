"""Entrypoint: page config, global style, navigation and the decision control room.   Run:  streamlit run streamlit_app/app.py"""
import streamlit as st

st.set_page_config(page_title="HR Analytics · Retention Optimizer", page_icon="🧭", layout="wide", initial_sidebar_state="auto")

from ui.icons import svg
from utils import data, state, style

style.inject()

pages = {
    "Start": [st.Page("views/landing.py", title="Home", icon=":material/home:", default=True)],
    "Understand": [st.Page("views/data_trust.py", title="Data Trust", icon=":material/verified_user:", url_path="data-trust"),
                   st.Page("views/eda_who_leaves.py", title="Who Leaves", icon=":material/groups:", url_path="who-leaves")],
    "Predict": [st.Page("views/risk_engine.py", title="Risk Engine", icon=":material/query_stats:", url_path="risk-engine"),
                st.Page("views/risk_simulator.py", title="Risk Simulator", icon=":material/psychology:", url_path="risk-simulator")],
    "Decide": [st.Page("views/optimizer_lab.py", title="Optimizer Lab", icon=":material/calculate:", url_path="optimizer-lab"),
               st.Page("views/scenarios.py", title="Scenarios", icon=":material/science:", url_path="scenarios"),
               st.Page("views/fairness.py", title="Fairness & Equity", icon=":material/balance:", url_path="fairness")],
    "Act": [st.Page("views/employee_lookup.py", title="Employee Lookup", icon=":material/person_search:", url_path="employee-lookup"),
            st.Page("views/recommendations.py", title="Action Plan", icon=":material/task_alt:", url_path="action-plan")],
}
nav = st.navigation(pages, position="top")

with st.sidebar:
    style.md(f"""<div class="brand"><div class="brand-lg">{svg('target', 22)}</div><div><b>Retention Optimizer</b><span>HR Analytics · IBM attrition data</span></div></div>""")
    if nav.url_path in state.DECISION_PAGES:
        style.md(f'<div class="side-h">{svg("sliders", 15)} Control room</div>')
        state.controls()
        st.caption("Every chart, KPI and plan on the decision pages re-solves from these assumptions.")
    else:
        style.md("""<div class="side-q"><b>The question</b>With a limited budget, which employees should we try to keep, and with which action, so that the company saves the most money?</div>""")
        style.md(f'<div class="side-h" style="margin-top:18px">{svg("route", 15)} How to read this app</div>')
        style.md("""<div class="side-q">Follow the top menu from left to right: <b style="display:inline;font-size:inherit">Understand → Predict → Decide → Act</b>. Pages under <i>Decide</i> and <i>Act</i> have a Control room here in the sidebar.</div>""")

data.guard()
nav.run()
