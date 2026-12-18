import streamlit.components.v1 as components
from utils.style import read
def render(height=600):
    components.html(read("html/hero_network.html"), height=height)
def timeline(height=330):
    components.html(read("html/story_timeline.html"), height=height)
