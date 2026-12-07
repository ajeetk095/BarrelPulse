import streamlit as st

from core import config as C
from core import gwp3_config as G
from core import gwp3_pipeline as P
from ui import components as ui
from ui import controls as ctl
from ui import state

# ------------------------------------------------------------------ data (cached; no controls on this page)
cfg = G.GWP3Config(end="")                 # latest complete month of the bundled/cached data
res = ctl.safe_run(cfg)
v = P.latest_view(cfg) if res is not None else None
m_t = res.metrics["test"] if res is not None else None
market = st.session_state.get("mkt.result")

# ------------------------------------------------------------------ hero
st.markdown(f'<section class="bp-hero" aria-label="Overview"><div class="bp-crumb">{C.APP_NAME} › <b>Home</b></div>'
            f'<h1 class="big">Barrel<b>Pulse</b></h1>'
            f'<div class="lead">Read market regimes and stress-test portfolios: Hidden-Markov regimes with Bayesian networks for crude oil, '
            f'plus live Monte-Carlo simulation on the world\'s 100 largest companies.</div></section>', unsafe_allow_html=True)
if res is not None:
    ui.kpis([("Latest month", f"{v['month']:%b %Y}", "complete monthly data", ""),
             ("Current oil regime", v["regime"], f"{v['months_in_regime']} month(s) in a row", {"Bear": "bear", "Bull": "bull"}.get(v["regime"], "stag")),
             ("Test accuracy", ui.pct(m_t["accuracy"]), f"majority baseline {ui.pct(m_t['majority_acc'])}", "bear" if m_t["accuracy"] < m_t["majority_acc"] else "bull"),
             ("Companies tracked", "100", "global top-100, ref. 31 Mar 2026", "acc")])
c1, c2, _ = st.columns([1.3, 1.3, 3])
if c1.button("Run a market simulation", type="primary", icon=":material/play_arrow:", key="home.cta"):
    st.switch_page("views/market_simulation.py")
if c2.button("Open regime lab", icon=":material/science:", key="home.cta2"):
    st.switch_page("views/simulation_lab.py")

# ------------------------------------------------------------------ overview cards
ui.section("Overview")
a, b = st.columns(2)
with a:
    st.markdown("**Oil regime read-out**")
    if res is None:
        ui.empty_state("Model unavailable", "See the message above; the rest of the app still works.")
    else:
        ctl.data_banner(cfg)
        ui.insight("Today's read-out", f"{v['regime']} regime in {v['months_in_regime']:d} consecutive month(s) to {v['month']:%b %Y}.",
                   f"Next month (HMM): {v['hmm_next'].round(2).to_dict()}.", "Regimes persist; expect continuity unless conditions shift.",
                   "Context for monitoring risk.", "Monthly resolution; not a price forecast.", ui.stamp(res))
with b:
    st.markdown("**Portfolio summary** (last market simulation)")
    if market is None:
        ui.empty_state("No portfolio simulated yet", "Open **Global Market Simulation** to build one from the top-100 companies.")
    else:
        sm = market["res"].summary
        ui.insight(f"{len(market['used'])} companies · {sm['horizon_days']}-day horizon",
                   f"Expected value {ui.money(sm['expected_value'])} from {ui.money(market['res'].cfg.initial_value)}.",
                   f"VaR {sm['confidence']:.0%}: {ui.money(sm['var_value'])}; chance of loss {sm['prob_loss']:.0%}.",
                   "Dispersion, not a prediction, is the useful output.", "Shows the size of plausible losses.",
                   "Estimated from past data only." + (" Synthetic demo data." if market["bundle"].is_synthetic else ""), market["bundle"].fetched_utc)

# ------------------------------------------------------------------ feature access
ui.section("Explore")
ui.nav_cards([("views/market_simulation.py", "Global Market Simulation", ":material/public:", "Filter the top-100 by country and sector, pull live prices, simulate a portfolio."),
              ("views/simulation_lab.py", "Regime Simulation Lab", ":material/science:", "Configure and run the HMM + Bayesian-network pipeline."),
              ("views/scenario.py", "Scenario Explorer (analytics)", ":material/tune:", "Set VIX, dollar, industry and energy-CPI conditions."),
              ("views/forecasting.py", "Forecasting Results (reports)", ":material/query_stats:", "Accuracy metrics, baselines, confusion matrices, exports."),
              ("views/risk.py", "Risk & Robustness", ":material/shield:", "Monte-Carlo regime paths, sweeps and robustness tables."),
              ("views/settings.py", "Settings", ":material/settings:", "Default data source, caches and API-key status.")])

# ------------------------------------------------------------------ recent activity
ui.section("Recent activity", "Kept for this session only.")
x, y, z = st.columns(3)
with x:
    st.markdown("**Latest simulations**"); ui.feed(state.recent("simulation", 4), "No simulations yet", "Run one from the Simulation pages.")
with y:
    st.markdown("**Recent portfolios**"); ui.feed(state.recent("portfolio", 4), "No portfolios yet", "Build one in Global Market Simulation.")
with z:
    st.markdown("**Recent reports**"); ui.feed(state.recent("report", 4), "No exports yet", "Downloads you make appear here.")

# ------------------------------------------------------------------ insights
ui.section("Insights")
i1, i2, i3 = st.columns(3)
with i1:
    st.markdown("**Alerts**")
    shown = False
    if res is not None and m_t["accuracy"] < m_t["majority_acc"]:
        ui.callout("warn", "Model below naive baseline", f"Test accuracy {ui.pct(m_t['accuracy'])} vs {ui.pct(m_t['majority_acc'])} for always predicting the most common regime.")
        shown = True
    for w in (P.dataset_info(cfg)["warnings"][:2] if res is not None else []):
        ui.callout("note", "Data notice", w); shown = True
    for n in state.notifications()[:2]:
        ui.callout("warn" if n["level"] != "err" else "err", "Notification", n["text"]); shown = True
    if not shown:
        ui.empty_state("No alerts", "Everything looks fine.")
with i2:
    st.markdown("**Recommendations**")
    ui.callout("plain", "Stress-test before you trust", "Compare any regime signal with the naive 'same as last month' rule before using it.")
    ui.callout("plain", "Use long windows for risk", "In Global Market Simulation, prefer 3Y+ history and the bootstrap method to capture fat tails.")
with i3:
    st.markdown("**Performance highlights**")
    if res is not None:
        ui.callout("note", "Honest headline", "The network is not shown to beat the naive majority-regime rule on held-out months (64.0% vs 68.0% in the submitted notebook). "
                   "Its value is a transparent pipeline you can stress-test, not a trading signal.")
    else:
        ui.empty_state("No highlights yet")
ui.disclaimer()
