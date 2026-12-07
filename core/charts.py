"""Shared Plotly layout, colour map and the Bayesian-network DAG chart (used by ``gwp3_charts``)."""
from __future__ import annotations

import math
from typing import Optional, Sequence

import numpy as np
import plotly.graph_objects as go

from . import config as C
from .bn_engine import BNModel

T = C.THEME
FONT = dict(family=C.FONT_STACK, color=T["text"], size=13)
COLORWAY = [T["accent"], "#F472B6", T["gold"], "#A3E635", "#A78BFA", "#FB923C", T["bull"], T["info"]]


def color_map(names: Sequence[str]) -> dict[str, str]:
    """Consistent colours: Bear/Stagnant/Bull fixed; other state counts get a red→gold→green ramp."""
    if all(n in C.REGIME_COLORS for n in names):
        return {n: C.REGIME_COLORS[n] for n in names}
    ramp = [T["bear"], "#FB923C", T["stagnant"], "#A3E635", T["bull"]]
    n = len(names)
    idx = np.linspace(0, len(ramp) - 1, n)
    return {nm: ramp[int(round(i))] for nm, i in zip(names, idx)}


def _layout(fig: go.Figure, title: str, xtitle: Optional[str] = None, ytitle: Optional[str] = None,
            height: int = 380, legend: bool = True) -> go.Figure:
    fig.update_layout(
        title=dict(text=title, x=0.0, xanchor="left", font=dict(size=16, color=T["text"])),
        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor=T["surface"],
        font=FONT, height=height, margin=dict(l=60, r=24, t=64, b=56),
        showlegend=legend, hovermode="closest",
        colorway=COLORWAY,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0,
                    bgcolor="rgba(0,0,0,0)", font=dict(size=12)),
        hoverlabel=dict(bgcolor=T["surface2"], bordercolor=T["border"], font=dict(color=T["text"])),
    )
    fig.update_xaxes(gridcolor=T["border"], zerolinecolor=T["border"], linecolor=T["border"],
                     title=dict(text=xtitle) if xtitle else None)
    fig.update_yaxes(gridcolor=T["border"], zerolinecolor=T["border"], linecolor=T["border"],
                     title=dict(text=ytitle) if ytitle else None)
    return fig


def _positions(nodes: list[str], target: str) -> dict[str, tuple[float, float]]:
    pos = {}
    others = [n for n in nodes if n != target]
    if target in nodes:
        pos[target] = (0.0, 0.0)
    for i, n in enumerate(others):
        a = math.pi / 2 + 2 * math.pi * i / max(len(others), 1)
        pos[n] = (1.5 * math.cos(a), 1.2 * math.sin(a))
    return pos


def fig_dag(bn: BNModel, target: str = C.TARGET_NODE, height: int = 460) -> go.Figure:
    pos = _positions(bn.nodes, target)
    fig = go.Figure()
    r = 0.26
    for a, b in sorted(bn.edges):
        (x0, y0), (x1, y1) = pos[a], pos[b]
        d = math.hypot(x1 - x0, y1 - y0) or 1
        ux, uy = (x1 - x0) / d, (y1 - y0) / d
        fig.add_annotation(x=x1 - ux * r, y=y1 - uy * r, ax=x0 + ux * r, ay=y0 + uy * r, xref="x", yref="y",
                           axref="x", ayref="y", showarrow=True, arrowhead=3, arrowsize=1.4, arrowwidth=2.4,
                           arrowcolor=T["accent"], text="")
        fig.add_trace(go.Scatter(x=[(x0 + x1) / 2], y=[(y0 + y1) / 2], mode="markers", marker=dict(size=14, opacity=0),
                                 hovertemplate=f"<b>{a} → {b}</b><br>parents of {b}: {', '.join(bn.parents_of(b))}<extra></extra>",
                                 showlegend=False))
    xs = [pos[n][0] for n in bn.nodes]
    ys = [pos[n][1] for n in bn.nodes]
    fig.add_trace(go.Scatter(
        x=xs, y=ys, mode="markers+text", text=[n.replace("_", "<br>") for n in bn.nodes], textposition="middle center",
        textfont=dict(size=11, color=T["bg"]),
        marker=dict(size=84, color=[T["accent"] if n == target else T["gold"] if bn.parents_of(n) or bn.children_of(n) else "#5A6670"
                                    for n in bn.nodes], line=dict(color=T["text"], width=1.5)),
        customdata=[[", ".join(bn.parents_of(n)) or "none", ", ".join(bn.children_of(n)) or "none"] for n in bn.nodes],
        hovertemplate="<b>%{text}</b><br>parents: %{customdata[0]}<br>children: %{customdata[1]}<extra></extra>", showlegend=False))
    fig.update_xaxes(visible=False, range=[-2.4, 2.4])
    fig.update_yaxes(visible=False, range=[-1.9, 1.9], scaleanchor="x", scaleratio=0.8)
    _layout(fig, "Learned Bayesian-network structure (directed acyclic graph)", height=height, legend=False)
    fig.update_layout(margin=dict(l=10, r=10, t=64, b=10))
    return fig
