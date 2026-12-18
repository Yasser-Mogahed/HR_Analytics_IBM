"""Live budget-constrained assignment (MILP, PuLP + CBC), rebuilt from outputs/employees_scored.csv.
One action per employee; maximise  eff * risk_drop * V - cost  s.t. total cost <= budget (same model as notebook Part 6)."""
import numpy as np, pandas as pd, pulp, streamlit as st

ACTIONS = ["Overtime relief", "Salary raise (+10%)", "Training (+2 sessions)", "Stock option (+1 level)", "Flexible work (+1 WLB)"]

@st.cache_data(show_spinner=False)
def solve(df, budget, repl_pct, eff, cost_mult):
    V = repl_pct * 12 * df.MonthlyIncome.values
    G, C, D = [], [], []
    for a in ACTIONS:
        d, c = df[f"risk_drop__{a}"].fillna(0).values, df[f"cost__{a}"].values * cost_mult
        D.append(d); C.append(c); G.append(eff * d * V - c)
    G, C, D = (np.nan_to_num(np.array(m).T, nan=-1e9) for m in (G, C, D))
    ok = (D > 0) & (G > 0)
    ii, kk = np.where(ok)
    prob = pulp.LpProblem("retention", pulp.LpMaximize)
    x = {(i, k): pulp.LpVariable(f"x_{i}_{k}", cat="Binary") for i, k in zip(ii, kk)}
    prob += pulp.lpSum(G[i, k] * v for (i, k), v in x.items())
    prob += pulp.lpSum(C[i, k] * v for (i, k), v in x.items()) <= budget
    by = {}
    for (i, k), v in x.items(): by.setdefault(i, []).append(v)
    for i, vs in by.items(): prob += pulp.lpSum(vs) <= 1
    prob.solve(pulp.PULP_CBC_CMD(msg=0, timeLimit=30, gapRel=0.001))
    sel = [(i, k) for (i, k), v in x.items() if (v.value() or 0) > .5]
    rows = [dict(EmployeeNumber=df.EmployeeNumber.iat[i], JobRole=df.JobRole.iat[i], Department=df.Department.iat[i], risk=df.risk.iat[i],
                 action=ACTIONS[k], cost=C[i, k], net_gain=G[i, k], prevented=eff * D[i, k], gross=eff * D[i, k] * V[i]) for i, k in sel]
    plan = pd.DataFrame(rows, columns=["EmployeeNumber", "JobRole", "Department", "risk", "action", "cost", "net_gain", "prevented", "gross"])
    cost, net = plan.cost.sum(), plan.net_gain.sum()
    hi = df.risk >= df.risk.quantile(.8)
    k = dict(supported=len(plan), cost=cost, prevented=plan.prevented.sum(), net=net, roi=net / cost if cost else 0,
             per_retained=cost / plan.prevented.sum() if len(plan) else 0, coverage=plan.EmployeeNumber.isin(df.EmployeeNumber[hi]).sum() / hi.sum())
    return plan, k
