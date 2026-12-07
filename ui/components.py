"""Reusable presentation components. All HTML is single-line (Markdown never mistakes indentation for code) and escaped."""
from __future__ import annotations

import html
import re
from datetime import datetime, timezone
from typing import Iterable, Optional

import pandas as pd
import streamlit as st

from core import config as C


def _inline(md: str) -> str:
    """Tiny inline-Markdown → HTML (bold, code, italics); everything else is escaped."""
    s = html.escape(md)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"`(.+?)`", r"<code>\1</code>", s)
    s = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<i>\1</i>", s)
    return s.replace("\n", "<br>")


# ------------------------------------------------------------ page chrome ---
def page_header(title: str, subtitle: str = "", group: str = "") -> None:
    """Breadcrumb (Home › group › title) + the page's single H1 + one-line purpose."""
    trail = [html.escape(C.APP_NAME)] + ([html.escape(group)] if group else []) + [f"<b>{html.escape(title)}</b>"]
    crumb = f'<nav class="bp-crumb" aria-label="Breadcrumb">{" › ".join(trail)}</nav>'
    sub = f'<div class="bp-sub">{_inline(subtitle)}</div>' if subtitle else ""
    st.markdown(f'{crumb}<h1 class="bp-title">{html.escape(title)}</h1>{sub}', unsafe_allow_html=True)


def section(title: str, desc: str = "") -> None:
    d = f'<div class="bp-secd">{_inline(desc)}</div>' if desc else ""
    st.markdown(f'<h2 class="bp-sec">{html.escape(title)}</h2>{d}', unsafe_allow_html=True)


def disclaimer() -> None:
    st.markdown('<div class="bp-disc" role="note">Academic research application (MScFE 660, GWP3). It describes historical data and model-implied '
                'probabilities; it does not forecast prices or give investment advice. Live quotes are informational and may be delayed.</div>',
                unsafe_allow_html=True)


# ------------------------------------------------------------- primitives ---
def badge(text: str, tone: str = "") -> str:
    return f'<span class="bp-badge {tone}">{html.escape(text)}</span>'


def badges(items: Iterable[tuple[str, str]]) -> None:
    st.markdown("".join(badge(t, tone) for t, tone in items), unsafe_allow_html=True)


def callout(kind: str, title: str, body: str) -> None:
    """kind: plain | warn | note | ok | err."""
    role = "alert" if kind == "err" else "status"
    st.markdown(f'<div class="bp-callout {kind}" role="{role}"><div class="t">{html.escape(title)}</div><div>{_inline(body)}</div></div>',
                unsafe_allow_html=True)


def kpis(items: list[tuple[str, str, str, str]]) -> None:
    """items: (label, value, sub, tone) with tone in '', bull, bear, stag, acc."""
    cols = st.columns(len(items))
    for col, (l, v, s, tone) in zip(cols, items):
        col.markdown(f'<div class="bp-kpi {tone}" role="group" aria-label="{html.escape(l)}"><div class="l">{html.escape(l)}</div>'
                     f'<div class="v">{html.escape(str(v))}</div><div class="s">{html.escape(s)}</div></div>', unsafe_allow_html=True)


def cards(items: list[tuple[str, str]], per_row: int = 3) -> None:
    for i in range(0, len(items), per_row):
        cols = st.columns(per_row)
        for col, (t, b) in zip(cols, items[i:i + per_row]):
            col.markdown(f'<div class="bp-card"><h4>{html.escape(t)}</h4><p>{_inline(b)}</p></div>', unsafe_allow_html=True)


def nav_cards(items: list[tuple[str, str, str, str]], per_row: int = 3) -> None:
    """Navigation cards: (page path, label, material icon, description). Real links → keyboard accessible."""
    for i in range(0, len(items), per_row):
        cols = st.columns(per_row)
        for col, (path, label, icon, desc) in zip(cols, items[i:i + per_row]):
            with col.container(border=True):
                st.page_link(path, label=label, icon=icon, width="stretch")
                st.caption(desc)


def empty_state(title: str, body: str = "") -> None:
    st.markdown(f'<div class="bp-empty" role="status"><b>{html.escape(title)}</b>{_inline(body)}</div>', unsafe_allow_html=True)


def feed(items: list[dict], empty_title: str, empty_body: str = "") -> None:
    if not items:
        empty_state(empty_title, empty_body)
        return
    lis = "".join(f'<li>{html.escape(a["title"])}<span class="when">{html.escape(a.get("detail", ""))} · {html.escape(a["when"])}</span></li>' for a in items)
    st.markdown(f'<ul class="bp-feed">{lis}</ul>', unsafe_allow_html=True)


def pct(x: float) -> str:
    return "n/a" if x != x else f"{100 * x:.1f}%"


def money(x: float, ccy: str = "$") -> str:
    return f"{ccy}{x:,.0f}"


def stamp(res) -> str:
    last = res.prep.raw.index[-1].strftime("%b %Y")
    return f"Data to {last} · computed {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}"


def insight(title: str, observation: str, evidence: str, interpretation: str, relevance: str, uncertainty: str, timestamp: str) -> None:
    rows = [("Observation", observation), ("Evidence", evidence), ("Interpretation", interpretation),
            ("Why it matters", relevance), ("Uncertainty", uncertainty)]
    body = "".join(f"<div><b>{k}.</b> {html.escape(v)}</div>" for k, v in rows)
    st.markdown(f'<div class="bp-card"><h4>{html.escape(title)}</h4>{body}<div class="muted" style="margin-top:.4rem;font-size:.8rem">{html.escape(timestamp)}</div></div>',
                unsafe_allow_html=True)


def provenance(kind: str) -> None:
    if kind == "computed":
        badges([("Computed in this app", "ok"), ("FRED snapshot · 2006–2024 · 4 macro nodes", "info")])
    elif kind == "recorded":
        badges([("Recorded from submitted notebook", "warn"), ("not re-run here — data unreachable", "warn")])
    else:
        badges([("Verified against Alvi (2018) PDF", "info")])
