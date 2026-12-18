import plotly.graph_objects as go
from utils.charts import finish, ORANGE, BLUE, AQUA
def gauge(value, title, suffix="%", rng=(0, 100), color=ORANGE, h=250):
    fig = go.Figure(go.Indicator(mode="gauge+number", value=value, number=dict(suffix=suffix, font=dict(size=40)),
        title=dict(text=title, font=dict(size=14)), gauge=dict(axis=dict(range=list(rng)), bar=dict(color=color, thickness=.3),
        bgcolor="rgba(255,255,255,.05)", borderwidth=0, steps=[dict(range=[rng[0], rng[1]*.25], color="rgba(20,211,165,.15)"),
        dict(range=[rng[1]*.5, rng[1]], color="rgba(244,114,48,.15)")])))
    return finish(fig, h)
