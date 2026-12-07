import streamlit as st

from core import config as C
from core import gwp3_config as G
from ui import components as ui

ui.page_header("Terms & Privacy", "Plain-language terms of use and how this app handles data.", "Account")
d = G.DEVELOPER
t1, t2 = st.tabs(["Terms of use", "Privacy"])
with t1:
    st.markdown(f"""
**Purpose.** {C.APP_NAME} is an academic research application ({C.COURSE}, {C.ASSIGNMENT}, {C.GROUP}).

**Not advice.** Nothing here is investment, legal or tax advice, a recommendation or an offer. Models describe historical data; simulations are not forecasts.

**Data.** Market data come from third-party providers (FRED, EIA, Yahoo Finance) and may be delayed, incomplete or wrong. Their own terms apply. The company list is a dated reference ranking.

**No warranty.** The software is provided "as is"; see the repository licence. Use is at your own risk.
""")
with t2:
    st.markdown(f"""
**What stays in your session.** Settings, simulation results, the activity feed and notifications are kept in your browser session on the server and are discarded when the session ends.

**What is sent out.** Requests for market data go to the providers above from the app's server (they see the server, not you). The optional contact form sends the text you type to the developer's mailbox.

**Cookies / analytics.** The app sets no tracking cookies and Streamlit usage statistics are disabled in the project config.

Questions: [{d['email']}](mailto:{d['email']}).
""")
ui.disclaimer()
