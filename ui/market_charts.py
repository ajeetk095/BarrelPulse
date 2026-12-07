"""Plotly figures for the Global Market Simulation page (units, period and source stated in every title/axis)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from core import config as C
from core.charts import _layout

T = C.THEME


def _rgba(hex_: str, a: float) -> str:
    h = hex_.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{a})"


def fig_fan(pct: pd.DataFrame, initial: float, title: str) -> go.Figure:
    x = list(range(len(pct)))
    fig = go.Figure()
    for lo, hi, a, name in (("p5", "p95", .12, "5–95%"), ("p25", "p75", .25, "25–75%")):
        fig.add_trace(go.Scatter(x=x, y=pct[hi], line=dict(width=0), showlegend=False, hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=x, y=pct[lo], fill="tonexty", fillcolor=_rgba(T["accent"], a), line=dict(width=0), name=f"{name} range"))
    fig.add_trace(go.Scatter(x=x, y=pct["p50"], name="Median", line=dict(color=T["accent"], width=2.5)))
    fig.add_hline(y=initial, line=dict(color=T["muted"], dash="dot"), annotation_text="Initial value")
    return _layout(fig, title, "Trading days ahead", "Portfolio value (USD)", 420)


def fig_terminal(terminal: np.ndarray, initial: float, var_value: float, confidence: float) -> go.Figure:
    fig = go.Figure(go.Histogram(x=terminal, nbinsx=60, marker_color=T["accent"], opacity=.85, name="Simulated outcomes"))
    fig.add_vline(x=initial, line=dict(color=T["muted"], dash="dot"), annotation_text="Initial")
    fig.add_vline(x=initial - var_value, line=dict(color=T["bear"], width=2), annotation_text=f"VaR {confidence:.0%}", annotation_position="top left")
    return _layout(fig, "Distribution of portfolio value at the horizon", "Portfolio value (USD)", "Number of paths", 380, legend=False)


def fig_backtest(bt: pd.Series) -> go.Figure:
    fig = go.Figure(go.Scatter(x=bt.index, y=bt.values, line=dict(color=T["gold"], width=2), name="Backtest"))
    return _layout(fig, "Historical value of the same weights over the lookback window (USD)", "Date", "Portfolio value (USD)", 340, legend=False)


def fig_corr(corr: pd.DataFrame) -> go.Figure:
    fig = go.Figure(go.Heatmap(z=corr.values, x=list(corr.columns), y=list(corr.index), zmin=-1, zmax=1, colorscale="RdBu_r",
                               colorbar=dict(title="ρ"), hovertemplate="%{y} / %{x}: %{z:.2f}<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    return _layout(fig, "Daily-return correlation (USD log returns)", None, None, 520, legend=False)


def fig_risk_share(df: pd.DataFrame) -> go.Figure:
    d = df.sort_values("risk_contribution", ascending=False).head(20)
    fig = go.Figure([go.Bar(x=d["label"], y=d["weight"], name="Weight", marker_color=T["info"]),
                     go.Bar(x=d["label"], y=d["risk_contribution"], name="Share of portfolio risk", marker_color=T["gold"])])
    fig.update_layout(barmode="group")
    fig.update_yaxes(tickformat=".0%")
    return _layout(fig, "Capital weight vs share of risk (top 20)", "Company", "Share", 360)


def fig_movers(q: pd.DataFrame, col: str, title: str) -> go.Figure:
    d = q.sort_values(col)
    d = pd.concat([d.head(8), d.tail(8)]).drop_duplicates("ticker") if len(d) > 16 else d
    colors = [T["bull"] if v >= 0 else T["bear"] for v in d[col]]
    fig = go.Figure(go.Bar(x=d["ticker"], y=d[col], marker_color=colors, hovertemplate="%{x}: %{y:.2%}<extra></extra>"))
    fig.update_yaxes(tickformat=".1%")
    return _layout(fig, title, "Ticker", "Change", 320, legend=False)
