import plotly.graph_objects as go
import plotly.io as pio

BLUE, DEEP, SKY, CORAL, AQUA, GREY, VIOLET, AMBER = "#4d97ff", "#2f7df6", "#9cccff", "#ff7a45", "#19d3b0", "#8a9bb8", "#8b7cf6", "#ffc857"
INK, PANEL, TEXT = "#060b18", "#0e1a35", "#e8eefc"
SEQ = ["#10285a", "#2f7df6", "#9cccff"]
RISK_SCALE = ["#10285a", "#2f7df6", "#ff7a45"]
GRID = "rgba(160,190,255,.09)"

pio.templates["hr"] = go.layout.Template(
    layout=dict(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Plus Jakarta Sans, Inter, system-ui, sans-serif", color=TEXT, size=13),
                colorway=[BLUE, CORAL, AQUA, VIOLET, AMBER, GREY], margin=dict(l=8, r=8, t=52, b=8),
                xaxis=dict(gridcolor=GRID, zerolinecolor="rgba(160,190,255,.25)", linecolor="rgba(160,190,255,.15)", automargin=True),
                yaxis=dict(gridcolor=GRID, zerolinecolor="rgba(160,190,255,.25)", linecolor="rgba(160,190,255,.15)", automargin=True),
                hoverlabel=dict(bgcolor=PANEL, bordercolor="rgba(120,170,255,.4)", font=dict(family="Plus Jakarta Sans, Inter", color=TEXT)),
                legend=dict(bgcolor="rgba(0,0,0,0)", orientation="h", yanchor="bottom", y=1.0, x=0, xanchor="left"), transition=dict(duration=500, easing="cubic-in-out"),
                bargap=0.28, uniformtext=dict(minsize=10, mode="show")),
    data=dict(bar=[go.Bar(marker=dict(cornerradius=7))]))
pio.templates.default = "hr"


def usd(v, short=False):
    a = abs(v)
    if short and a >= 1e6:
        s = f"${a / 1e6:,.2f}M"
    elif short and a >= 1e4:
        s = f"${a / 1e3:,.0f}K"
    else:
        s = f"${a:,.0f}"
    return "-" + s if v < 0 else s


def pct(v, d=0):
    return f"{v:.{d}%}"


def finish(fig, h=380, title=None, sub=None):
    t = None
    if title:
        t = dict(text=f"<b>{title}</b>" + (f"<br><span style='font-size:12px;color:#8a9bb8'>{sub}</span>" if sub else ""), x=0, xanchor="left", font=dict(size=16))
    fig.update_layout(height=h, title=t, margin=dict(l=8, r=12, t=100 if sub else 72, b=8) if title else dict(l=8, r=12, t=24, b=8))
    return fig


def rate_bars(g, avg, title, horizontal=False, sub=None):
    """g: DataFrame indexed by group with columns rate and n."""
    cols = [CORAL if r > avg else "#4a628f" for r in g.rate]
    txt = [f"{r:.0%} · n={n}" for r, n in zip(g.rate, g.n)]
    lab = g.index.astype(str)
    fig = go.Figure(go.Bar(x=g.rate if horizontal else lab, y=lab if horizontal else g.rate, orientation="h" if horizontal else "v", marker_color=cols,
                           text=txt, textposition="outside", cliponaxis=False))
    if horizontal:
        fig.add_vline(x=avg, line_dash="dash", line_color=TEXT, opacity=.6, annotation_text=f"company {avg:.1%}", annotation_position="top")
        fig.update_xaxes(tickformat=".0%", range=[0, max(g.rate.max() * 1.3, avg * 1.3)])
    else:
        fig.add_hline(y=avg, line_dash="dash", line_color=TEXT, opacity=.6, annotation_text=f"company {avg:.1%}", annotation_position="top left")
        fig.update_yaxes(tickformat=".0%", range=[0, max(g.rate.max() * 1.3, avg * 1.3)])
    return finish(fig, max(360, 34 * len(g) + 120) if horizontal else 380, title, sub)


def gauge(value, title, suffix="%", rng=(0, 100), color=CORAL, h=250, ref=None):
    ind = dict(mode="gauge+number" + ("+delta" if ref is not None else ""), value=value, number=dict(suffix=suffix, font=dict(size=44, family="Space Grotesk")),
               title=dict(text=title, font=dict(size=14, color="#8a9bb8")),
               gauge=dict(axis=dict(range=list(rng), tickcolor="#5d7099"), bar=dict(color=color, thickness=.32), bgcolor="rgba(255,255,255,.05)", borderwidth=0,
                          steps=[dict(range=[rng[0], rng[1] * .25], color="rgba(25,211,176,.14)"), dict(range=[rng[1] * .25, rng[1] * .5], color="rgba(77,151,255,.10)"),
                                 dict(range=[rng[1] * .5, rng[1]], color="rgba(255,122,69,.16)")]))
    if ref is not None:
        ind["delta"] = dict(reference=ref, suffix=suffix, increasing=dict(color=CORAL), decreasing=dict(color=AQUA))
    fig = go.Figure(go.Indicator(**ind))
    fig.update_layout(height=h, margin=dict(l=20, r=20, t=40, b=0))
    return fig


def donut(labels, values, colors, center=None, h=300, title=None):
    fig = go.Figure(go.Pie(labels=labels, values=values, hole=.68, marker=dict(colors=colors, line=dict(color=INK, width=3)), textinfo="percent", sort=False,
                           direction="clockwise", hovertemplate="%{label}: %{value}<extra></extra>"))
    if center:
        fig.add_annotation(text=center, showarrow=False, font=dict(size=22, family="Space Grotesk", color=TEXT))
    fig.update_layout(showlegend=True, legend=dict(orientation="h", x=.5, xanchor="center", y=-0.04, yanchor="top"))
    return finish(fig, h, title)
