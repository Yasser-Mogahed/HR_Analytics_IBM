import json
import pandas as pd
import streamlit as st
from utils.paths import OUTPUTS_DIR, DATA_DIR

def missing(name):
    st.warning(f"`outputs/{name}` was not found. Run Notebook/HR_Prescriptive_Analytics.ipynb (Run All) to create it, then refresh this page.")

@st.cache_data(show_spinner=False)
def csv(name, **kw):
    p = OUTPUTS_DIR / name
    return pd.read_csv(p, **kw) if p.exists() else None

@st.cache_data(show_spinner=False)
def js(name):
    p = OUTPUTS_DIR / name
    return json.loads(p.read_text()) if p.exists() else None

@st.cache_data(show_spinner=False)
def employees():
    df = csv("employees_scored.csv")
    if df is not None:
        return df
    xl = next(iter(DATA_DIR.glob("*.xlsx")), None)
    if xl is None:
        return None
    raw = pd.read_excel(xl, sheet_name="EmployeeAttrition")
    raw["Attrition_flag"] = (raw.Attrition == "Yes").astype(int)
    return raw

def need(df, name):
    if df is None:
        missing(name); st.stop()
    return df
