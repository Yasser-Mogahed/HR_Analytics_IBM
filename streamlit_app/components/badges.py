import streamlit as st
def assumption(text="ASSUMPTION"):
    st.markdown(f"<span class='badge assume'>{text}</span>", unsafe_allow_html=True)
def tag(text, kind="ok"):
    return f"<span class='badge {kind}'>{text}</span>"
