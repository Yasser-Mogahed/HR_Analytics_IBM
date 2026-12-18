import plotly.graph_objects as go
import plotly.io as pio
BLUE, ORANGE, AQUA, GREY, VIOLET = "#3b8bf0", "#f47230", "#14d3a5", "#8b97ab", "#8b6cf0"
INK, PANEL, TEXT = "#070b16", "#0f1729", "#e6ebf5"
pio.templates["hr"] = go.layout.Template(layout=dict(
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Inter, sans-serif", color=TEXT, size=13),
    colorway=[BLUE, ORANGE, AQUA, VIOLET, GREY], margin=dict(l=10, r=10, t=44, b=10),
    xaxis=dict(gridcolor="rgba(255,255,255,.06)", zerolinecolor="rgba(255,255,255,.15)"),
    yaxis=dict(gridcolor="rgba(255,255,255,.06)", zerolinecolor="rgba(255,255,255,.15)"),
    hoverlabel=dict(bgcolor=PANEL, font_family="Inter"), transition=dict(duration=600, easing="cubic-in-out"),
    legend=dict(bgcolor="rgba(0,0,0,0)")))
pio.templates.default = "hr"

def usd(v):
    return f"-${abs(v):,.0f}" if v < 0 else f"${v:,.0f}"

def finish(fig, h=380, title=None):
    fig.update_layout(height=h, title=dict(text=title, x=0, font=dict(size=15)) if title else None)
    return fig

def rate_bars(g, avg, title, horizontal=False):
    cols = [ORANGE if r > avg else GREY for r in g.rate]
    txt = [f"{r:.0%}  n={n}" for r, n in zip(g.rate, g.n)]
    fig = go.Figure(go.Bar(x=g.rate if horizontal else g.index.astype(str), y=g.index.astype(str) if horizontal else g.rate,
                           orientation="h" if horizontal else "v", marker_color=cols, text=txt, textposition="outside", cliponaxis=False))
    (fig.add_vline if horizontal else fig.add_hline)(**{"x" if horizontal else "y": avg}, line_dash="dash", line_color=TEXT, annotation_text=f"company {avg:.1%}")
    fig.update_xaxes(tickformat=".0%") if horizontal else fig.update_yaxes(tickformat=".0%", range=[0, g.rate.max() * 1.3])
    return finish(fig, 400 if not horizontal else 440, title)
