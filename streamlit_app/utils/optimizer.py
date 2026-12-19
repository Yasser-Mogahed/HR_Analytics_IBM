"""Decision engine: the same budget-constrained assignment model as notebook Part 6 (MILP, PuLP + CBC), plus strategy comparison
and Monte Carlo. One action per employee; maximise  effectiveness * risk_drop * value - cost  subject to total cost <= budget."""
import numpy as np
import pandas as pd
import pulp
import streamlit as st
from utils import data

BASE = dict(budget=150_000, repl=0.50, eff=0.50, cmult=1.0, floor=0.0, allowed=None, dept_cap=False, reserve=0.0)
SEED = 42


@st.cache_resource(show_spinner=False)
def mats():
    df = data.employees()
    acts = [c.split("__", 1)[1] for c in df.columns if c.startswith("risk_drop__")]
    D = np.column_stack([df[f"risk_drop__{a}"].fillna(0).values for a in acts])
    C0 = np.column_stack([df[f"cost__{a}"].values for a in acts]).astype(float)
    cols = []
    for a in acts:
        if a.startswith("Overtime"): cols.append((df.OverTime == "Yes").values)
        elif a.startswith("Training"): cols.append((df.TrainingTimesLastYear < 6).values)
        elif a.startswith("Stock"): cols.append((df.StockOptionLevel < 3).values)
        elif a.startswith("Flexible"): cols.append((df.WorkLifeBalance < 4).values)
        else: cols.append(np.ones(len(df), bool))
    E = np.column_stack(cols)
    hc = df.Department.value_counts(normalize=True)
    return dict(df=df, acts=acts, D=D, C0=C0, E=E, SAL=12 * df.MonthlyIncome.values.astype(float), risk=df.risk.values,
                HIGH=df.risk.values >= np.quantile(df.risk.values, 0.80), q1=(df.IncomeBand == "Q1 lowest").values, dept=df.Department.values,
                caps={d: min(1.0, float(hc[d]) + 0.15) for d in hc.index}, N=len(df))


def economics(repl, eff, cmult, floor=0.0):
    M = mats()
    V = np.maximum(repl * M["SAL"], floor)
    C = M["C0"] * cmult
    G = eff * M["D"] * V[:, None] - C
    return V, C, G


def _kpis(i, k, V, C, eff, budget):
    M = mats()
    i, k = np.asarray(i, int), np.asarray(k, int)
    cost = C[i, k].sum()
    prevented = (eff * M["D"][i, k]).sum()
    gross = (eff * M["D"][i, k] * V[i]).sum()
    net = gross - cost
    return dict(supported=int(len(i)), cost=float(cost), prevented=float(prevented), gross=float(gross), net=float(net),
                roi=float(net / cost) if cost > 0 else 0.0, per_retained=float(cost / prevented) if prevented > 0 else 0.0,
                coverage=float(M["HIGH"][i].sum() / M["HIGH"].sum()) if len(i) else 0.0, budget_used=float(cost / budget) if budget else 0.0)


def _milp(budget, G, C, allowed, dept_cap, reserve, relax=False, time_limit=30):
    M = mats()
    mask = M["E"] & (G > 0) & (M["D"] > 0)
    if allowed is not None:
        mask[:, [j for j, a in enumerate(M["acts"]) if a not in allowed]] = False
    ii, kk = np.where(mask)
    prob = pulp.LpProblem("retention", pulp.LpMaximize)
    cat = "Continuous" if relax else "Binary"
    x = {(i, k): pulp.LpVariable(f"x_{i}_{k}", 0, 1, cat=cat) for i, k in zip(ii, kk)}
    if not x:
        return np.array([], int), np.array([], int), "Optimal", 0.0
    prob += pulp.lpSum(G[i, k] * v for (i, k), v in x.items())
    prob += pulp.lpSum(C[i, k] * v for (i, k), v in x.items()) <= budget
    by = {}
    for (i, k), v in x.items():
        by.setdefault(i, []).append(v)
    for vs in by.values():
        prob += pulp.lpSum(vs) <= 1
    if dept_cap:
        for d, share in M["caps"].items():
            mem = [(i, k, v) for (i, k), v in x.items() if M["dept"][i] == d]
            if mem:
                prob += pulp.lpSum(C[i, k] * v for i, k, v in mem) <= share * budget
    if reserve > 0:
        mem = [(i, k, v) for (i, k), v in x.items() if M["q1"][i]]
        prob += pulp.lpSum(C[i, k] * v for i, k, v in mem) >= reserve * budget
    prob.solve(pulp.PULP_CBC_CMD(msg=0, timeLimit=time_limit, gapRel=0.001))
    status = pulp.LpStatus[prob.status]
    if status not in ("Optimal",) and not x:
        return np.array([], int), np.array([], int), status, 0.0
    sel = [(i, k) for (i, k), v in x.items() if (v.value() or 0) > 0.5] if not relax else []
    obj = float(pulp.value(prob.objective) or 0.0)
    return np.array([s[0] for s in sel], int), np.array([s[1] for s in sel], int), status, obj


@st.cache_data(show_spinner=False)
def solve(budget=BASE["budget"], repl=BASE["repl"], eff=BASE["eff"], cmult=BASE["cmult"], floor=0.0, allowed=None, dept_cap=False, reserve=0.0):
    """Returns (plan DataFrame, KPI dict, meta dict). `allowed` is a tuple of action names or None for all."""
    M = mats()
    V, C, G = economics(repl, eff, cmult, floor)
    i, k, status, obj = _milp(budget, G, C, allowed, dept_cap, reserve)
    if status == "Infeasible":
        i = k = np.array([], int)
    _, _, _, bound = _milp(budget, G, C, allowed, dept_cap, reserve, relax=True)
    kp = _kpis(i, k, V, C, eff, budget)
    df = M["df"]
    plan = pd.DataFrame({
        "EmployeeNumber": df.EmployeeNumber.values[i], "JobRole": df.JobRole.values[i], "Department": df.Department.values[i], "OverTime": df.OverTime.values[i],
        "AgeBand": df.AgeBand.values[i], "IncomeBand": df.IncomeBand.values[i], "risk": M["risk"][i], "action": [M["acts"][j] for j in k],
        "cost": C[i, k], "risk_drop_pp": 100 * eff * M["D"][i, k], "prevented": eff * M["D"][i, k], "gross": eff * M["D"][i, k] * V[i], "net_gain": G[i, k], "idx": i})
    plan["return_per_dollar"] = np.where(plan.cost > 0, plan.net_gain / plan.cost, 0.0)
    plan = plan.sort_values("net_gain", ascending=False).reset_index(drop=True)
    meta = dict(status=status, objective=obj, bound=bound, gap=(bound - obj) / bound if bound > 0 else 0.0)
    return plan, kp, meta


def current(A):
    """Solve with the assumptions held in the session (see utils.state)."""
    return solve(A["budget"], A["repl"], A["eff"], A["cmult"], A["floor"], tuple(A["allowed"]) if A["allowed"] is not None else None, A["dept_cap"], A["reserve"])


# ---------------------------------------------------------------- strategies (same rules as notebook 6.3)
def _fill(pairs, C, budget):
    rem, si, sk, used = budget, [], [], set()
    Cl = C
    for i, k in pairs:
        if i in used:
            continue
        c = Cl[i][k]
        if c <= rem:
            si.append(i); sk.append(k); used.add(i); rem -= c
    return np.array(si, int), np.array(sk, int)


@st.cache_data(show_spinner=False)
def strategies(budget, repl, eff, cmult, draws=100):
    M = mats()
    V, C, G = economics(repl, eff, cmult)
    Cl = C.tolist()
    E, D, N, acts = M["E"], M["D"], M["N"], M["acts"]
    opts = [np.flatnonzero(E[i]) for i in range(N)]
    rng = np.random.default_rng(SEED)

    def rand(only=None):
        out = []
        for _ in range(draws):
            pairs = []
            for i in rng.permutation(N):
                o = opts[i] if only is None else [k for k in opts[i] if k == only]
                if len(o):
                    pairs.append((i, int(o[rng.integers(len(o))])))
            out.append(_kpis(*_fill(pairs, Cl, budget), V, C, eff, budget))
        return pd.DataFrame(out).mean().to_dict()

    k_ot = next(j for j, a in enumerate(acts) if a.startswith("Overtime")); k_raise = next(j for j, a in enumerate(acts) if a.startswith("Salary"))
    tp = [(i, int(opts[i][np.argmax(D[i, opts[i]])])) for i in np.argsort(-M["risk"]) if len(opts[i])]
    ii, kk = np.where(E & (G > 0)); o = np.argsort(-(G[ii, kk] / C[ii, kk]))
    zero = dict(supported=0, cost=0.0, prevented=0.0, gross=0.0, net=0.0, roi=0.0, per_retained=0.0, coverage=0.0, budget_used=0.0)
    res = {"Do nothing": zero, "Random targeting": rand(), "Blanket raise": rand(k_raise), "Overtime relief rule": rand(k_ot),
           "Top-risk first": _kpis(*_fill(tp, Cl, budget), V, C, eff, budget),
           "Greedy by return": _kpis(*_fill(zip(ii[o], kk[o]), Cl, budget), V, C, eff, budget),
           "Optimized (MILP)": solve(budget, repl, eff, cmult)[1]}
    return pd.DataFrame(res).T


# ---------------------------------------------------------------- Monte Carlo (same as notebook 7.6)
@st.cache_data(show_spinner=False)
def monte_carlo(idx, act_idx, n_sims=2000):
    M = mats()
    i, k = np.asarray(idx, int), np.asarray(act_idx, int)
    if len(i) == 0:
        return np.zeros(n_sims)
    rng = np.random.default_rng(SEED)
    eff = rng.uniform(.10, .75, n_sims); repl = rng.uniform(.30, 1.0, n_sims); cm = rng.uniform(.75, 1.25, n_sims)
    noise = rng.lognormal(mean=-0.5 * 0.3 ** 2, sigma=0.3, size=(n_sims, len(i)))
    gross = eff * repl * (noise * M["D"][i, k] * M["SAL"][i]).sum(axis=1)
    return gross - cm * M["C0"][i, k].sum()


def mc_of_plan(plan):
    M = mats()
    if plan.empty:
        return monte_carlo((), ())
    k = [M["acts"].index(a) for a in plan.action]
    return monte_carlo(tuple(int(x) for x in plan.idx), tuple(k))


def employee_options(emp_id, repl, eff, cmult, floor=0.0):
    """Per-action economics for one employee under the current assumptions."""
    M = mats()
    i = int(np.flatnonzero(M["df"].EmployeeNumber.values == emp_id)[0])
    V, C, G = economics(repl, eff, cmult, floor)
    rows = []
    for j, a in enumerate(M["acts"]):
        if not M["E"][i, j]:
            continue
        rows.append(dict(action=a, risk_drop_pp=100 * eff * M["D"][i, j], cost=C[i, j], gross=eff * M["D"][i, j] * V[i], net_gain=G[i, j],
                         ret=G[i, j] / C[i, j] if C[i, j] else 0.0))
    return i, pd.DataFrame(rows)
