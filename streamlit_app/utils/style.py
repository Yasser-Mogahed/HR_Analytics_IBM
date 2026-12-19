import streamlit as st
from utils.paths import ASSETS_DIR


def read(rel):
    return (ASSETS_DIR / rel).read_text(encoding="utf-8")


def H(s):
    """Flatten an HTML snippet so Markdown never mistakes indentation for a code block, and escape $ so it is never read as maths."""
    return " ".join(line.strip() for line in s.strip().splitlines() if line.strip()).replace("$", "&#36;")


def md(s):
    st.markdown(H(s), unsafe_allow_html=True)


def inject():
    st.markdown(f"<style>{read('css/theme.css')}\n{read('css/animations.css')}</style>", unsafe_allow_html=True)
