"""Single registry of pages → used by ``app.py`` (router), the header search, home cards and the footer."""
from __future__ import annotations

import streamlit as st

# (group, [(path, title, icon)])  — first page of the first group is the default
STRUCTURE = [
    ("Overview", [("views/home.py", "Home", ":material/home:")]),
    ("Simulation", [("views/market_simulation.py", "Global Market Simulation", ":material/public:"),
                    ("views/simulation_lab.py", "Regime Simulation Lab", ":material/science:"),
                    ("views/scenario.py", "Scenario Explorer", ":material/tune:"),
                    ("views/risk.py", "Risk & Robustness", ":material/shield:")]),
    ("Analytics", [("views/live_market.py", "Oil Market Monitor", ":material/sensors:"),
                   ("views/data_splits.py", "Data & Splits", ":material/database:"),
                   ("views/validation.py", "Validation & Replication", ":material/fact_check:"),
                   ("views/forecasting.py", "Forecasting Results", ":material/query_stats:"),
                   ("views/improvements.py", "Model Improvements", ":material/build:")]),
    ("Research", [("views/contributions.py", "Contributions", ":material/checklist:"),
                  ("views/discussion.py", "Discussion", ":material/forum:"),
                  ("views/methodology.py", "Methodology & Data", ":material/rule:"),
                  ("views/about.py", "About", ":material/info:")]),
    ("Account", [("views/settings.py", "Settings", ":material/settings:"),
                 ("views/legal.py", "Terms & Privacy", ":material/policy:"),
                 ("views/developer.py", "Developer Profile", ":material/person:")]),
]
HOME = "views/home.py"
GROUP_BY_PATH = {path: g for g, items in STRUCTURE for path, _, _ in items}


def build_pages() -> dict[str, list]:
    return {g: [st.Page(path, title=title, icon=icon, default=(path == HOME)) for path, title, icon in items] for g, items in STRUCTURE}


def title_of(path: str) -> str:
    return next(t for _, items in STRUCTURE for p, t, _ in items if p == path)
