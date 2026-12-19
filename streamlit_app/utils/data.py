"""Data access. Every number shown in the app comes from files in outputs/ (written by the notebook via scripts/build_app_data.py)."""
import json
import pandas as pd
import streamlit as st
from utils.paths import OUTPUTS_DIR

REQUIRED = ["employees_scored.csv", "kpis.json", "assumptions.json", "model_comparison.csv", "strategy_comparison.csv", "budget_sweep.csv",
            "sensitivity_tornado.csv", "scenario_budget_x_effectiveness.csv", "policy_scenarios.csv", "robustness.csv", "monte_carlo.csv",
            "fairness_audit.csv", "fairness_selection_rate_ratios.csv", "data_quality_log.csv", "data_dictionary.csv", "retention_plan.csv"]


def missing_files():
    return [f for f in REQUIRED if not (OUTPUTS_DIR / f).exists()]


def guard():
    """Stop the page with a clear instruction if the notebook outputs are not there yet."""
    miss = missing_files()
    if miss:
        st.error("The app needs the notebook outputs, and these files are missing from `outputs/`: " + ", ".join(f"`{m}`" for m in miss))
        st.markdown("Create them once from the repository root, then refresh this page:")
        st.code("pip install -r requirements.txt nbformat nbclient ipykernel\npython scripts/build_app_data.py", language="bash")
        st.stop()


@st.cache_data(show_spinner=False)
def csv(name, **kw):
    p = OUTPUTS_DIR / name
    return pd.read_csv(p, **kw) if p.exists() else None


@st.cache_data(show_spinner=False)
def js(name):
    p = OUTPUTS_DIR / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


@st.cache_data(show_spinner=False)
def employees():
    return pd.read_csv(OUTPUTS_DIR / "employees_scored.csv")


def kpis():
    return js("kpis.json")


def assumptions():
    return js("assumptions.json")
