import streamlit as st
def go_button(page, label):
    st.page_link(page, label=label, width="stretch")
