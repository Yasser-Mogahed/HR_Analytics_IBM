"""The calibrated logistic-regression risk model (saved by the notebook) and its what-if actions."""
import joblib
import numpy as np
import pandas as pd
import streamlit as st
from utils import data
from utils.paths import OUTPUTS_DIR

NUM_FEATS = ["DistanceFromHome", "Education", "EnvironmentSatisfaction", "JobInvolvement", "JobLevel", "JobSatisfaction", "MonthlyIncome",
             "NumCompaniesWorked", "PercentSalaryHike", "PerformanceRating", "RelationshipSatisfaction", "TotalWorkingYears",
             "TrainingTimesLastYear", "WorkLifeBalance", "YearsAtCompany", "YearsInCurrentRole", "YearsSinceLastPromotion", "YearsWithCurrManager"]
CAT_FEATS = ["BusinessTravel", "Department", "EducationField", "JobRole", "OverTime", "StockOptionLevel"]
ACTION_ORDER = ["Overtime relief", "Salary raise (+10%)", "Training (+2 sessions)", "Stock option (+1 level)", "Flexible work (+1 WLB)"]

FRIENDLY = {"DistanceFromHome": "Commute distance", "Education": "Education level", "EnvironmentSatisfaction": "Environment satisfaction", "JobInvolvement": "Job involvement",
            "JobLevel": "Job level", "JobSatisfaction": "Job satisfaction", "LogMonthlyIncome": "Monthly income", "NumCompaniesWorked": "Previous employers",
            "PercentSalaryHike": "Last salary hike", "PerformanceRating": "Performance rating", "RelationshipSatisfaction": "Relationship satisfaction",
            "TotalWorkingYears": "Total career years", "TrainingTimesLastYear": "Training last year", "WorkLifeBalance": "Work-life balance",
            "YearsAtCompany": "Years at company", "YearsInCurrentRole": "Years in role", "YearsSinceLastPromotion": "Years since promotion",
            "YearsWithCurrManager": "Years with manager", "BusinessTravel": "Business travel", "Department": "Department", "EducationField": "Education field",
            "JobRole": "Job role", "OverTime": "Overtime", "StockOptionLevel": "Stock options"}


def make_X(d):
    """Model inputs from a frame with the original columns (identical to the notebook)."""
    X = d[NUM_FEATS + CAT_FEATS].copy()
    X["LogMonthlyIncome"] = np.log(X.pop("MonthlyIncome").astype(float))
    X["StockOptionLevel"] = X["StockOptionLevel"].astype(int).astype(str)
    return X


def action_names():
    return [c.split("__", 1)[1] for c in data.employees().columns if c.startswith("risk_drop__")]


def apply_action(d, action):
    """What-if change for one action (mirrors ACTIONS in the notebook)."""
    d = d.copy()
    pct = data.assumptions()["salary_raise_pct"]
    if action.startswith("Overtime"):
        d["OverTime"] = "No"
    elif action.startswith("Salary"):
        d["MonthlyIncome"] = d["MonthlyIncome"] * (1 + pct)
    elif action.startswith("Training"):
        d["TrainingTimesLastYear"] = np.minimum(d["TrainingTimesLastYear"] + 2, 6)
    elif action.startswith("Stock"):
        d["StockOptionLevel"] = np.minimum(d["StockOptionLevel"].astype(int) + 1, 3)
    elif action.startswith("Flexible"):
        d["WorkLifeBalance"] = np.minimum(d["WorkLifeBalance"] + 1, 4)
    return d


def eligible(row, action):
    """Who can receive an action (mirrors the notebook)."""
    if action.startswith("Overtime"):
        return row["OverTime"] == "Yes"
    if action.startswith("Training"):
        return row["TrainingTimesLastYear"] < 6
    if action.startswith("Stock"):
        return int(row["StockOptionLevel"]) < 3
    if action.startswith("Flexible"):
        return row["WorkLifeBalance"] < 4
    return True


def action_cost(row, action):
    a = data.assumptions()
    if action.startswith("Salary"):
        return 12 * a["salary_raise_pct"] * float(row["MonthlyIncome"])
    key = [k for k in a["action_flat_cost"] if k.split(" (")[0] == action.split(" (")[0]][0]
    return float(a["action_flat_cost"][key])


@st.cache_resource(show_spinner=False)
def load():
    """Saved model from the notebook; if it cannot be read (different scikit-learn), refit the same pipeline on the scored data."""
    try:
        obj = joblib.load(OUTPUTS_DIR / "attrition_model.joblib")
        model = obj["model"]
        df = data.employees().head(5)
        model.predict_proba(make_X(df))
        return model, "saved notebook model"
    except Exception:
        from sklearn.compose import ColumnTransformer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import Pipeline
        from sklearn.preprocessing import OneHotEncoder, StandardScaler
        df = data.employees()
        X, y = make_X(df), df["Attrition_flag"]
        num = [c for c in X.columns if c not in CAT_FEATS]
        pipe = Pipeline([("pre", ColumnTransformer([("num", StandardScaler(), num), ("cat", OneHotEncoder(handle_unknown="ignore"), CAT_FEATS)])),
                         ("m", LogisticRegression(C=0.3, max_iter=3000))])
        return pipe.fit(X, y), "refit in app (same pipeline, C=0.3)"


def predict(frame):
    return load()[0].predict_proba(make_X(frame))[:, 1]


def _clf(model):
    m = model.named_steps["m"]
    return getattr(m, "best_estimator_", m)


@st.cache_resource(show_spinner=False)
def _baseline():
    model = load()[0]
    X = make_X(data.employees())
    Xt = model.named_steps["pre"].transform(X)
    Xt = Xt.toarray() if hasattr(Xt, "toarray") else np.asarray(Xt)
    return Xt.mean(axis=0)


def groups():
    model = load()[0]
    names = model.named_steps["pre"].get_feature_names_out()
    out = []
    for n in names:
        raw = n.split("__", 1)[1]
        g = next((c for c in CAT_FEATS if raw.startswith(c + "_")), raw)
        out.append(g)
    return np.array(out), names


def drivers(frame):
    """Contribution of every input (in log-odds, relative to the average employee). Positive = pushes risk up. Works for the logistic model."""
    model = load()[0]
    clf = _clf(model)
    if not hasattr(clf, "coef_"):
        return None
    Xt = model.named_steps["pre"].transform(make_X(frame))
    Xt = Xt.toarray() if hasattr(Xt, "toarray") else np.asarray(Xt)
    contrib = (Xt - _baseline()) * clf.coef_[0]
    g, _ = groups()
    res = pd.DataFrame(contrib).T
    res["g"] = g
    res = res.groupby("g").sum()
    res.index = [FRIENDLY.get(i, i) for i in res.index]
    return res.iloc[:, 0] if res.shape[1] == 1 else res


def odds_table():
    """Odds-ratio change per input (for the driver chart)."""
    model = load()[0]
    clf = _clf(model)
    if not hasattr(clf, "coef_"):
        return None
    _, names = groups()
    s = pd.Series(clf.coef_[0], index=[n.split("__", 1)[1] for n in names])
    return s
