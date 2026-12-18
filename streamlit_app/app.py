"""Entrypoint only: page config, global style, navigation. Run: streamlit run streamlit_app/app.py"""
import streamlit as st
from utils import style

st.set_page_config(page_title="HR Analytics · Retention Optimizer", page_icon="🧭", layout="wide", initial_sidebar_state="collapsed")
style.inject()
pages = [
    st.Page("views/landing.py", title="Home", icon="🏠", default=True),
    st.Page("views/data_trust.py", title="Data Trust", icon="🛡️"),
    st.Page("views/eda_who_leaves.py", title="Who Leaves", icon="🔎"),
    st.Page("views/risk_engine.py", title="Risk Engine", icon="🎯"),
    st.Page("views/optimizer_lab.py", title="Optimizer Lab", icon="🧮"),
    st.Page("views/scenarios.py", title="Scenarios", icon="🌪️"),
    st.Page("views/employee_lookup.py", title="Employee Lookup", icon="👤"),
    st.Page("views/recommendations.py", title="Recommendations", icon="✅"),
]
try:
    nav = st.navigation(pages, position="top")
except TypeError:
    nav = st.navigation(pages)
nav.run()
