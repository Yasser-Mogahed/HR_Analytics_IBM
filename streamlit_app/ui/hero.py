import json
import streamlit as st
import streamlit.components.v1 as components


def _embed(html, height):
    """st.iframe on new Streamlit (components.html is deprecated), components.html on older."""
    if hasattr(st, "iframe"):
        st.iframe(html, height=height)
    else:
        components.html(html, height=height)
from utils.style import read


def hero(n, left, budget, net, roi, funded=0, height=560):
    html = (read("html/hero.html").replace("__H__", str(height)).replace("__N__", f"{n:,}").replace("__LEFT__", f"{left:,}")
            .replace("__LEAVE__", f"{100 * left / n:.1f}").replace("__STAY__", f"{100 - 100 * left / n:.1f}")
            .replace("__BUDGET__", f"{budget / 1000:,.0f}").replace("__NET__", f"{net / 1000:,.0f}").replace("__ROI__", f"{roi:.2f}").replace("__FUND__", f"{100 * funded / n:.1f}"))
    _embed(html, height + 8)


def countup(items, height=150):
    """items: dict(v, l, c colour, i symbol, pre, suf, d decimals)."""
    _embed(read("html/countup.html").replace("__ITEMS__", json.dumps(items)), height)
