import streamlit as st

from core import config as C
from core import gwp3_pipeline as P
from core.secrets import get_secret
from ui import components as ui
from ui import state

ui.page_header("Settings", "Preferences for this browser session and the status of optional data keys.", "Account")
st.session_state.setdefault("settings.data_mode", "Bundled snapshot")

ui.section("Data")
with st.container(border=True):
    st.radio("Default data source for the regime pages", ["Bundled snapshot", "Live (fetch now)"], key="settings.data_mode", horizontal=True,
             help="Used as the starting value of the Data source control on each regime page. Live falls back to cache, then the bundled snapshot.")
    st.caption("Applies to pages you open (or reset) after changing it.")
    if st.button("Clear cached data & results", icon=":material/delete_sweep:", key="settings.clear"):
        st.cache_data.clear()
        P._dataset.cache_clear(); P.run_cached.cache_clear()
        for k in ("lab.result", "mkt.result"):
            st.session_state.pop(k, None)
        st.success("Caches and stored results cleared.")

ui.section("Optional API keys", "Keys live in Streamlit secrets or environment variables — they are never shown here.")
a, b = st.columns(2)
for col, key, what in ((a, "FRED_API_KEY", "FRED daily series (higher rate limits)"), (b, "EIA_API_KEY", "EIA daily WTI spot")):
    with col.container(border=True):
        ok = bool(get_secret(key))
        ui.badges([("Configured" if ok else "Not set", "ok" if ok else "warn")])
        st.markdown(f"**{key}** — {what}")
        if not ok:
            st.caption("Optional. Without it the app uses public endpoints and Yahoo Finance.")
ui.callout("note", "Global Market Simulation", "Uses Yahoo Finance through the public `yfinance` client — no key needed.")

ui.section("Session")
with st.container(border=True):
    st.markdown(f"**{C.APP_NAME}** v{C.APP_VERSION}")
    st.caption(f"{len(st.session_state.get('activity', []))} activity item(s) and {len(state.notifications())} notification(s) are kept for this session only.")
    st.button("Clear activity & notifications", key="settings.clear_activity", icon=":material/history:",
              on_click=lambda: (st.session_state.pop("activity", None), state.clear_notifications()))
ui.disclaimer()
