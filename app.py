"""BarrelPulse — entry point. Run:  streamlit run app.py

Responsibilities (nothing else): page config, theme, global header, navigation router, global footer.
"""
import os
import sys

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core import config as C  # noqa: E402
from ui import layout, navigation, theme  # noqa: E402

st.set_page_config(page_title=f"{C.APP_NAME} — regimes & market simulation", page_icon=":material/oil_barrel:", layout="wide")
theme.inject()

pages = navigation.build_pages()
current = st.navigation(pages)      # registers the pages first so header links / search can resolve them
layout.render_header(pages)
current.run()
layout.render_footer()
