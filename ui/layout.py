"""Global chrome rendered by ``app.py`` around every page: header (lightweight, global) and footer."""
from __future__ import annotations

import html
from datetime import datetime, timezone

import streamlit as st

from core import config as C
from core import gwp3_config as G
from . import navigation as N
from . import state as S

_LOGO = ('<svg viewBox="0 0 32 32" role="img" aria-label="BarrelPulse logo"><rect width="32" height="32" rx="8" fill="#111820"/>'
         '<path d="M9 8h14v16H9z" fill="none" stroke="#22D3EE" stroke-width="2" stroke-linejoin="round"/>'
         '<path d="M9 13h14M9 19h14" stroke="#22D3EE" stroke-width="1.5" opacity=".55"/>'
         '<path d="M4 17h6l2-4 3 8 2-6 1.5 2H28" fill="none" stroke="#FBBF24" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def _go_to_page():
    choice = st.session_state.get("hdr.search")
    if choice:
        st.session_state["_goto"] = choice
        st.session_state["hdr.search"] = None


def render_header(pages: dict[str, list]) -> None:
    """Logo + name · global page search · notifications · profile menu. No page-specific controls."""
    flat = {p.title: p for items in pages.values() for p in items}
    note = S.notifications()
    brand, search, bell, user = st.columns([3, 4, 1.3, 1.3], vertical_alignment="center")
    brand.markdown(f'<div class="bp-brand">{_LOGO}<div><div class="name">Barrel<b>Pulse</b></div><div class="tag">{html.escape(C.TAGLINE)}</div></div></div>',
                   unsafe_allow_html=True)
    search.selectbox("Search pages", list(flat), index=None, placeholder="Search pages…", key="hdr.search", on_change=_go_to_page,
                     label_visibility="collapsed")
    with bell.popover(f"{len(note)}" if note else "", icon=":material/notifications:", help="Notifications", width="stretch"):
        if note:
            for n in note:
                {"err": st.error, "warn": st.warning}.get(n["level"], st.info)(f"{n['text']}  \n*{n['when']}*")
            st.button("Clear all", key="hdr.clear", on_click=S.clear_notifications, icon=":material/done_all:")
        else:
            st.caption("You're all caught up — no notifications.")
    with user.popover("Account", icon=":material/account_circle:", help="Profile menu", width="stretch"):
        st.markdown(f"**{G.DEVELOPER['name']}**  \n{C.COURSE} · {C.GROUP}")
        st.page_link("views/settings.py", label="Settings", icon=":material/settings:")
        st.page_link("views/developer.py", label="Developer profile", icon=":material/person:")
        st.page_link("views/about.py", label="About", icon=":material/info:")
    st.markdown('<hr class="bp-hr">', unsafe_allow_html=True)
    goto = st.session_state.pop("_goto", None)
    if goto in flat:
        st.switch_page(flat[goto])


def render_footer() -> None:
    year = datetime.now(timezone.utc).year
    d = G.DEVELOPER
    st.markdown('<div class="bp-foot" role="contentinfo">', unsafe_allow_html=True)
    a, b, c, e = st.columns([2.2, 1.4, 1.4, 1.4])
    a.markdown(f"**{C.APP_NAME}** · v{C.APP_VERSION}  \n{C.COURSE}, {C.ASSIGNMENT}, {C.GITHUB_REPO}  \n© {year} {d['name']} · {C.GROUP}. Academic research — not investment advice.")
    with b:
        st.caption("Help")
        st.page_link("views/about.py", label="About")
        st.page_link("views/methodology.py", label="Methodology & data")
    with c:
        st.caption("Support")
        st.link_button("Email support", f"mailto:{d['email']}?subject=BarrelPulse%20support", type="tertiary", icon=":material/mail:")
        st.page_link("views/developer.py", label="Contact the developer")
    with e:
        st.caption("Legal")
        st.page_link("views/legal.py", label="Terms & Privacy")
        st.link_button("Source on GitHub", c["GITHUB_REPO"], type="tertiary", icon=":material/code:")
    st.markdown("</div>", unsafe_allow_html=True)
