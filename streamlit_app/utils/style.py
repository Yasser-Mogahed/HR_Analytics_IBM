import streamlit as st
from utils.paths import ASSETS_DIR

def read(rel):
    return (ASSETS_DIR / rel).read_text(encoding="utf-8")

def inject():
    st.markdown(f"<style>{read('css/theme.css')}\n{read('css/animations.css')}</style>", unsafe_allow_html=True)

def hero(title, sub):
    st.markdown(f"<div class='ph'><h1>{title}</h1><p>{sub}</p></div>", unsafe_allow_html=True)

def sowhat(text):
    st.markdown(f"<div class='sowhat'>{text}</div>", unsafe_allow_html=True)
