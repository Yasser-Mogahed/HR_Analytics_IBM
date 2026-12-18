import streamlit as st
from components import gauges, badges
from utils import data, style

def render():
    style.hero("Can we trust the data?", "Every check is logged with its finding and action. No row was removed and no value was edited.")
    log = data.need(data.csv("data_quality_log.csv"), "data_quality_log.csv")
    dic = data.need(data.csv("data_dictionary.csv"), "data_dictionary.csv")
    vc = log.status.value_counts()
    passed = sum(vc.get(k, 0) for k in ("Pass", "Resolved", "Accepted"))
    c1, c2 = st.columns([1, 2])
    with c1:
        st.plotly_chart(gauges.gauge(round(100 * passed / len(log)), "Checks passed, resolved or accepted", color="#14d3a5"), width="stretch")
        st.markdown(" ".join(badges.tag(f"{k}: {v}", "ok" if k != "Issue" else "warn") for k, v in vc.items()), unsafe_allow_html=True)
    with c2:
        st.markdown("**Two issues were flagged.** Three columns never vary and were dropped. Daily, hourly and monthly rates do not match monthly income, so only `MonthlyIncome` is used for pay.")
        style.sowhat("Decision: the data is fit for analysis. Unusual values, such as senior salaries and long tenures, were judged plausible and kept.")
    t1, t2 = st.tabs(["Issue log", "Data dictionary"])
    with t1:
        f = st.multiselect("Status", sorted(log.status.dropna().unique()), default=sorted(log.status.dropna().unique()))
        st.dataframe(log[log.status.isin(f)], width="stretch", hide_index=True)
    with t2:
        col = st.selectbox("Column", dic.iloc[:, 0].tolist())
        row = dic[dic.iloc[:, 0] == col].iloc[0]
        st.markdown(f"**{row.iloc[0]}**: {row['description']} · scale: {row['unit_or_scale']} · role: `{row['role']}`")
        st.dataframe(dic, width="stretch", hide_index=True)
render()
