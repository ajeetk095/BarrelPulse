"""Session-scoped helpers: activity feed and notifications (nothing is persisted outside the session)."""
from __future__ import annotations

from datetime import datetime, timezone

import streamlit as st

_MAX = 30


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%d %b %H:%M UTC")


def log_activity(kind: str, title: str, detail: str = "") -> None:
    """kind: simulation | portfolio | report."""
    feed = st.session_state.setdefault("activity", [])
    feed.insert(0, {"kind": kind, "title": title, "detail": detail, "when": _now()})
    del feed[_MAX:]


def recent(kind: str | None = None, n: int = 5) -> list[dict]:
    feed = st.session_state.get("activity", [])
    return [a for a in feed if kind is None or a["kind"] == kind][:n]


def notify(level: str, text: str) -> None:
    """level: info | warn | err. De-duplicated by text."""
    items = st.session_state.setdefault("notifications", [])
    if not any(i["text"] == text for i in items):
        items.insert(0, {"level": level, "text": text, "when": _now()})
        del items[10:]


def notifications() -> list[dict]:
    return st.session_state.get("notifications", [])


def clear_notifications() -> None:
    st.session_state["notifications"] = []
