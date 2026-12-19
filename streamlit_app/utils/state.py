"""Decision assumptions shared by every page (kept in session_state, edited from the sidebar 'Control room')."""
import streamlit as st
from utils import optimizer as opt
from utils.model import action_names

DECISION_PAGES = {"optimizer-lab", "scenarios", "fairness", "risk-simulator", "employee-lookup", "action-plan"}


def A():
    if "A" not in st.session_state:
        st.session_state["A"] = dict(opt.BASE)
    return st.session_state["A"]


def is_base(a=None):
    a = a or A()
    return all(a[k] == opt.BASE[k] for k in opt.BASE)


def solve_args(a=None):
    a = a or A()
    return dict(budget=a["budget"], repl=a["repl"], eff=a["eff"], cmult=a["cmult"], floor=a["floor"],
                allowed=tuple(a["allowed"]) if a["allowed"] is not None else None, dept_cap=a["dept_cap"], reserve=a["reserve"])


def current():
    return opt.solve(**solve_args())


def _push():
    """Widgets -> shared assumptions."""
    s, a = st.session_state, A()
    a["budget"] = int(s["w_budget"]); a["repl"] = s["w_repl"] / 100; a["eff"] = s["w_eff"] / 100; a["cmult"] = float(s["w_cmult"])
    a["floor"] = float(s["w_floor"]); a["dept_cap"] = bool(s["w_dept"]); a["reserve"] = s["w_reserve"] / 100
    sel = list(s["w_allowed"]); a["allowed"] = None if len(sel) == len(action_names()) else sel


def _seed():
    """Shared assumptions -> widgets (needed because Streamlit drops the state of widgets that are not on the current page)."""
    s, a = st.session_state, A()
    s.setdefault("w_budget", int(a["budget"])); s.setdefault("w_repl", round(a["repl"] * 100)); s.setdefault("w_eff", round(a["eff"] * 100))
    s.setdefault("w_cmult", float(a["cmult"])); s.setdefault("w_floor", int(a["floor"])); s.setdefault("w_dept", bool(a["dept_cap"]))
    s.setdefault("w_reserve", round(a["reserve"] * 100)); s.setdefault("w_allowed", list(a["allowed"]) if a["allowed"] is not None else action_names())


def reset():
    st.session_state["A"] = dict(opt.BASE)
    for k in ["w_budget", "w_repl", "w_eff", "w_cmult", "w_floor", "w_dept", "w_reserve", "w_allowed"]:
        st.session_state.pop(k, None)


def controls():
    _seed()
    st.slider("Retention budget ($)", 25_000, 400_000, step=5_000, format="$%d", key="w_budget", on_change=_push, help="Total one-year spend on retention actions.")
    st.slider("Replacement cost (% of annual salary)", 25, 100, step=5, format="%d%%", key="w_repl", on_change=_push, help="ASSUMPTION: what it costs to replace someone who leaves.")
    st.slider("Action effectiveness (%)", 20, 100, step=5, format="%d%%", key="w_eff", on_change=_push, help="ASSUMPTION: share of the model's predicted risk drop that really happens.")
    st.slider("Action cost multiplier", 0.5, 1.5, step=0.05, format="×%.2f", key="w_cmult", on_change=_push, help="Scales every action cost (1.0 = notebook costs).")
    with st.expander("Policy rules", icon=":material/gavel:"):
        st.multiselect("Allowed actions", action_names(), key="w_allowed", on_change=_push)
        st.checkbox("Cap each department at headcount share + 15 pts", key="w_dept", on_change=_push)
        st.slider("Reserve for lowest-income quintile (% of budget)", 0, 40, step=5, format="%d%%", key="w_reserve", on_change=_push)
        st.slider("Replacement-cost floor ($)", 0, 40_000, step=2_500, format="$%d", key="w_floor", on_change=_push, help="Treat every leaver as costing at least this much (equity lever).")
    st.button("Reset to notebook base case", on_click=reset, icon=":material/restart_alt:", width="stretch", disabled=is_base())
