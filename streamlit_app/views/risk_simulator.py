import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from ui import kit
from utils import charts, data, model, optimizer as opt, state

NUM_KEYS = {"JobLevel": (1, 5), "Education": (1, 5), "StockOptionLevel": (0, 3), "PercentSalaryHike": (11, 25), "PerformanceRating": (1, 4), "TrainingTimesLastYear": (0, 6),
            "TotalWorkingYears": (0, 40), "YearsAtCompany": (0, 40), "YearsInCurrentRole": (0, 18), "YearsSinceLastPromotion": (0, 15), "YearsWithCurrManager": (0, 17), "NumCompaniesWorked": (0, 9),
            "JobSatisfaction": (1, 4), "EnvironmentSatisfaction": (1, 4), "RelationshipSatisfaction": (1, 4), "JobInvolvement": (1, 4), "WorkLifeBalance": (1, 4), "DistanceFromHome": (1, 29), "MonthlyIncome": (1000, 20000)}
CAT_KEYS = ["Department", "JobRole", "BusinessTravel", "OverTime", "EducationField"]
LABEL = {**model.FRIENDLY, "MonthlyIncome": "Monthly income ($)"}


def _load(row):
    for k in list(NUM_KEYS) + CAT_KEYS:
        v = row[k]
        st.session_state[f"sim_{k}"] = (int(v) if k in NUM_KEYS else str(v))


def _preset():
    df = data.employees()
    p = st.session_state["sim_preset"]
    if p == "Best-return employee in the plan":
        top = opt.solve()[0].iloc[0].EmployeeNumber
        r = df[df.EmployeeNumber == top].iloc[0]
    elif p == "Average employee":
        r = df.iloc[(df.risk - df.risk.median()).abs().argsort().iloc[0]]
    elif p == "Highest-risk employee":
        r = df.loc[df.risk.idxmax()]
    elif p == "Safest employee":
        r = df.loc[df.risk.idxmin()]
    else:
        r = df[df.EmployeeNumber == st.session_state.get("sim_emp", int(df.EmployeeNumber.min()))].iloc[0]
    _load(r)


def render():
    kit.header("STEP 03 · PREDICT", "zap", "Risk simulator",
               "Build any employee profile and the saved notebook model scores it live: the probability of leaving, why, and what each retention action would change. Start from a real employee and edit anything.", "Prediction engine")
    df = data.employees()
    _, source = model.load()
    if "sim_JobRole" not in st.session_state:
        st.session_state["sim_preset"] = "Best-return employee in the plan"; _preset()
    kit.chips([kit.chip(f"Model: logistic regression ({source})", "violet"), kit.chip("Age, gender and marital status are not inputs", "aqua")])

    left, right = st.columns([5, 6], gap="large")
    with left:
        with st.container(border=True):
            p1, p2 = st.columns([1.4, 1])
            p1.selectbox("Start from", ["Best-return employee in the plan", "Highest-risk employee", "Average employee", "Safest employee", "A specific employee"], key="sim_preset", on_change=_preset)
            if st.session_state["sim_preset"] == "A specific employee":
                p2.selectbox("Employee", sorted(df.EmployeeNumber), key="sim_emp", on_change=_preset)
            t1, t2, t3, t4 = st.tabs(["Role", "Pay & growth", "Tenure", "Experience"])
            with t1:
                dep = st.selectbox("Department", sorted(df.Department.unique()), key="sim_Department")
                roles = sorted(df[df.Department == dep].JobRole.unique())
                if st.session_state.get("sim_JobRole") not in roles:
                    st.session_state["sim_JobRole"] = roles[0]
                st.selectbox("Job role", roles, key="sim_JobRole")
                st.slider("Job level", 1, 5, key="sim_JobLevel")
                st.selectbox("Business travel", sorted(df.BusinessTravel.unique()), key="sim_BusinessTravel")
                st.selectbox("Overtime", ["No", "Yes"], key="sim_OverTime")
                st.selectbox("Education field", sorted(df.EducationField.unique()), key="sim_EducationField")
                st.slider("Education level", 1, 5, key="sim_Education")
                st.slider("Commute distance (miles)", 1, 29, key="sim_DistanceFromHome")
            with t2:
                st.slider("Monthly income ($)", 1000, 20000, step=50, key="sim_MonthlyIncome")
                st.slider("Stock option level", 0, 3, key="sim_StockOptionLevel")
                st.slider("Last salary hike (%)", 11, 25, key="sim_PercentSalaryHike")
                st.slider("Performance rating", 1, 4, key="sim_PerformanceRating")
                st.slider("Training sessions last year", 0, 6, key="sim_TrainingTimesLastYear")
            with t3:
                st.slider("Total career years", 0, 40, key="sim_TotalWorkingYears")
                st.slider("Years at company", 0, 40, key="sim_YearsAtCompany")
                st.slider("Years in current role", 0, 18, key="sim_YearsInCurrentRole")
                st.slider("Years since last promotion", 0, 15, key="sim_YearsSinceLastPromotion")
                st.slider("Years with current manager", 0, 17, key="sim_YearsWithCurrManager")
                st.slider("Previous employers", 0, 9, key="sim_NumCompaniesWorked")
            with t4:
                for k, lab in [("JobSatisfaction", "Job satisfaction"), ("EnvironmentSatisfaction", "Environment satisfaction"), ("RelationshipSatisfaction", "Relationship satisfaction"),
                               ("JobInvolvement", "Job involvement"), ("WorkLifeBalance", "Work-life balance")]:
                    st.slider(lab + " (1 low – 4 high)", 1, 4, key=f"sim_{k}")
    row = {k: st.session_state[f"sim_{k}"] for k in list(NUM_KEYS) + CAT_KEYS}
    frame = pd.DataFrame([row])
    problems = []
    if row["YearsInCurrentRole"] > row["YearsAtCompany"]: problems.append("years in role > years at company")
    if row["YearsWithCurrManager"] > row["YearsAtCompany"]: problems.append("years with manager > years at company")
    if row["YearsSinceLastPromotion"] > row["YearsAtCompany"]: problems.append("years since promotion > years at company")
    if row["YearsAtCompany"] > row["TotalWorkingYears"]: problems.append("years at company > career years")
    risk = float(model.predict(frame)[0])
    pct = float((df.risk < risk).mean())
    A = state.A()
    V = max(A["repl"] * 12 * row["MonthlyIncome"], A["floor"])
    rows = []
    for a in model.action_names():
        r = pd.Series(row)
        if not model.eligible(r, a):
            continue
        new = float(model.predict(model.apply_action(frame, a))[0])
        drop = max(0.0, risk - new)
        cost = model.action_cost(r, a) * A["cmult"]
        gain = A["eff"] * drop * V - cost
        rows.append(dict(action=a, new_risk=new, drop_pp=100 * drop, cost=cost, net_gain=gain, ret=gain / cost if cost else 0))
    opts = pd.DataFrame(rows)
    plan, _, _ = state.current()
    cutoff = float(plan.return_per_dollar.min()) if len(plan) else 0.0
    seg = "Low (<10%)" if risk < .10 else "Moderate (10-25%)" if risk < .25 else "High (25-50%)" if risk < .50 else "Very high (>50%)"

    with right:
        if problems:
            st.warning("This profile breaks a data rule from the quality checks (" + "; ".join(problems) + "). The score is still computed, but real employees never look like this.")
        g1, g2 = st.columns([1.2, 1])
        with g1:
            st.plotly_chart(charts.gauge(round(risk * 100, 1), "Predicted probability of leaving", color=charts.CORAL if risk >= .25 else charts.BLUE, ref=round(df.Attrition_flag.mean() * 100, 1), h=280), width="stretch")
        with g2:
            kit.kpis([dict(label="Risk band", value=seg.split(" (")[0], icon="gauge", tone="coral" if risk >= .25 else "aqua", hint=seg),
                      dict(label="Riskier than", value=f"{pct:.0%}", icon="users", tone="violet", hint="of all employees")], cols=1)
        drv = model.drivers(frame)
        if drv is not None:
            drv = drv.sort_values(key=abs, ascending=False).head(8).sort_values()
            fig = go.Figure(go.Bar(x=drv.values, y=drv.index, orientation="h", marker_color=[charts.CORAL if v > 0 else charts.BLUE for v in drv.values],
                                   text=[f"{v:+.2f}" for v in drv.values], textposition="outside", cliponaxis=False))
            fig.add_vline(x=0, line_color="#e8eefc", opacity=.6); fig.update_xaxes(title="push on the log-odds of leaving, vs the average employee", range=[min(drv.min() * 1.3, -.2), max(drv.max() * 1.3, .2)])
            st.plotly_chart(charts.finish(fig, 380, "Why this score?", "orange pushes risk up, blue pulls it down"), width="stretch")

    kit.section("What would each action change?", "Same what-if logic as the notebook, priced with the assumptions in the sidebar.", "flask")
    kit.assumption_bar()
    if opts.empty:
        st.info("No action applies to this profile.")
    else:
        best = opts.loc[opts.net_gain.idxmax()]
        x, y = st.columns([3, 2], gap="large")
        with x:
            o = opts.sort_values("net_gain")
            fig = go.Figure(go.Bar(x=o.net_gain, y=o.action, orientation="h", marker_color=[charts.AQUA if v > 0 else charts.CORAL for v in o.net_gain],
                                   text=[f"{charts.usd(g)} · −{d:.0f} pts" for g, d in zip(o.net_gain, o.drop_pp)], textposition="outside", cliponaxis=False))
            fig.add_vline(x=0, line_color="#e8eefc", opacity=.6); fig.update_xaxes(title="expected net gain if chosen ($)", range=[min(o.net_gain.min() * 3.2, -500), max(o.net_gain.max(), 1) * 1.9])
            st.plotly_chart(charts.finish(fig, 340, "Expected net gain per action", "risk drop shown after the effectiveness assumption"), width="stretch")
        with y:
            if best.net_gain > 0:
                funded = best.ret >= cutoff
                kit.card(f"Best action: {best.action}", f"Risk falls from <b>{risk:.1%}</b> to <b>{best.new_risk:.1%}</b> before the effectiveness haircut. Expected net gain <b>{charts.usd(best.net_gain)}</b> for a cost of <b>{charts.usd(best.cost)}</b>, "
                         f"a return of <b>{best.ret:.1f}x</b> per dollar.", "check", "aqua",
                         f"The live plan funds actions returning at least {cutoff:.1f}x: " + ("<b>this one would be funded.</b>" if funded else "<b>this one falls below the cut-off at the current budget.</b>"))
            else:
                kit.card("No action pays for itself", f"For this profile the best option loses {charts.usd(abs(best.net_gain))}. Keeping the person is worth less than any action costs, so the optimizer would spend the money elsewhere.", "alert", "coral")
        st.dataframe(opts.rename(columns=dict(action="Action", new_risk="Risk after", drop_pp="Risk drop (pts, after effectiveness)", cost="Cost ($)", net_gain="Net gain ($)", ret="Return per $")).round(3),
                     width="stretch", hide_index=True, column_config={"Risk after": st.column_config.ProgressColumn("Risk after", min_value=0, max_value=1, format="percent"), "Cost ($)": st.column_config.NumberColumn(format="$%d"),
                                                                       "Net gain ($)": st.column_config.NumberColumn(format="$%d"), "Return per $": st.column_config.NumberColumn(format="%.2fx"), "Risk drop (pts, after effectiveness)": st.column_config.NumberColumn(format="%.1f")})
    kit.insight("This simulator scores a hypothetical profile with the model fitted on all employees. The plan itself uses out-of-fold scores (each person is scored by a model that never saw them), so numbers for real employees can differ slightly.", "violet", "info", "Note")
    kit.next_step("views/optimizer_lab.py", "Continue: the optimizer lab", "Risk is known. Now we decide who gets which action under a real budget.")
    kit.footer()


render()
