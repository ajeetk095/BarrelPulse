"""Global Market Simulation — live prices of the world's 100 largest companies → filters → Monte-Carlo portfolio simulation.

Page pattern: header → filters → configuration → run (checks + progress) → results.
"""
from datetime import date, timedelta

import numpy as np
import pandas as pd
import streamlit as st

from services.market import data as D
from services.market import simulation as S
from services.market import universe as U
from ui import components as ui
from ui import market_charts as MC
from ui import state

ui.page_header("Global market simulation",
               "Filter the world's 100 largest companies by country and sector, pull their live prices, choose a time range and simulate a portfolio's future value.",
               "Simulation")

# ------------------------------------------------------------------ data access
@st.cache_data(show_spinner=False)
def _universe() -> pd.DataFrame:
    return U.load_universe()


@st.cache_data(ttl=900, show_spinner=False)
def _bundle(tickers: tuple, start: str, end: str, demo: bool) -> D.PriceBundle:
    meta = _universe()
    meta = meta[meta["ticker"].isin(tickers)]
    s, e = date.fromisoformat(start), date.fromisoformat(end)
    return D.synthetic_bundle(meta, s, e) if demo else D.load_bundle(meta, s, e)


@st.cache_data(ttl=60, show_spinner=False)
def _recent(tickers: tuple, demo: bool) -> D.PriceBundle:
    return _bundle(tickers, (date.today() - timedelta(days=14)).isoformat(), date.today().isoformat(), demo)


uni = _universe()
SOURCES = ["Live (Yahoo Finance)", "Demo (synthetic data)"]
FILTER_DEF = {"countries": [], "sectors": [], "query": "", "sort": "Rank (market cap)", "top_n": 25}
PARAM_DEF = {"range": "1Y", "source": SOURCES[0], "horizon": 252, "paths": 5000, "method": "gbm", "drift": "historical", "custom_ret": 7.0,
             "vol": "sample", "lam": 0.94, "weighting": "equal", "rebalance": "daily", "conf": 0.95, "init": 100_000, "seed": 42}
for k, v in {**FILTER_DEF, **PARAM_DEF}.items():
    st.session_state.setdefault(f"mkt.{k}", v)


def _reset(keys):
    for k in keys:
        st.session_state[f"mkt.{k}"] = {**FILTER_DEF, **PARAM_DEF}[k]


# ------------------------------------------------------------------ 1 filters
ui.section("1 · Filter companies", f"{len(uni)} companies · reference ranking {U.UNIVERSE_AS_OF}, source: {U.UNIVERSE_SOURCE}.")
with st.container(border=True):
    a, b = st.columns(2)
    a.multiselect("Country (empty = all)", sorted(uni["country"].unique()), key="mkt.countries", placeholder="All countries")
    b.multiselect("Sector (empty = all)", sorted(uni["sector"].unique()), key="mkt.sectors", placeholder="All sectors")
    c, d, e, f = st.columns([2, 2, 2, 1], vertical_alignment="bottom")
    c.text_input("Search name or ticker", key="mkt.query", placeholder="e.g. Toyota or NVDA")
    d.selectbox("Sort by", list(U.SORT_OPTIONS), key="mkt.sort")
    e.slider("Show top N by rank", 1, 100, key="mkt.top_n", help="Applied after the country / sector / search filters.")
    f.button("Reset", key="mkt.reset_filters", icon=":material/restart_alt:", on_click=_reset, args=(list(FILTER_DEF),), width="stretch")
filtered = U.filter_universe(uni, st.session_state["mkt.countries"], st.session_state["mkt.sectors"], st.session_state["mkt.query"],
                             st.session_state["mkt.sort"], st.session_state["mkt.top_n"])
st.caption(f"{len(filtered)} of {len(uni)} companies match.")
if filtered.empty:
    ui.empty_state("No companies match these filters", "Remove a country or sector, or clear the search box.")
    ui.disclaimer()
    st.stop()

fkey = abs(hash((tuple(st.session_state["mkt.countries"]), tuple(st.session_state["mkt.sectors"]), st.session_state["mkt.query"], st.session_state["mkt.top_n"])))
label = {r.ticker: f"{r.name} ({r.ticker}) · {r.country}" for r in filtered.itertuples()}
sel = st.multiselect("Companies in the portfolio (defaults to everything that matches the filters)", list(filtered["ticker"]),
                     default=list(filtered["ticker"]), format_func=label.get, key=f"mkt.sel.{fkey}")

# ------------------------------------------------------------------ 2 configuration
ui.section("2 · Time range, data & simulation settings")
with st.container(border=True):
    r1, r2 = st.columns([3, 2])
    r1.radio("Time range (history used to estimate risk)", D.RANGE_LABELS, horizontal=True, key="mkt.range",
             help="Look-back window of daily prices. Longer windows give steadier estimates but weigh old regimes equally.")
    r2.radio("Data source", SOURCES, horizontal=True, key="mkt.source")
    custom = None
    if st.session_state["mkt.range"] == "Custom":
        dr = st.date_input("Custom date range", value=(date.today() - timedelta(days=365), date.today()), max_value=date.today(), key="mkt.custom")
        custom = tuple(dr) if isinstance(dr, (list, tuple)) else None
    demo = st.session_state["mkt.source"] == SOURCES[1]
    if demo:
        ui.callout("warn", "Demo mode — synthetic data", "Prices are randomly generated for exploring the page. **They are not market data.** Switch to Live for real prices.")
    p1, p2, p3, p4 = st.columns(4)
    p1.slider("Horizon (trading days)", 5, 1260, key="mkt.horizon", help="252 ≈ one year.")
    p2.select_slider("Simulated paths", [500, 1000, 2000, 5000, 10000, 20000], key="mkt.paths")
    p3.selectbox("Method", list(S.METHODS), format_func=S.METHODS.get, key="mkt.method",
                 help="GBM: correlated normal returns. Bootstrap: resamples real historical days (keeps fat tails).")
    p4.selectbox("Portfolio weights", list(S.WEIGHTINGS), format_func=S.WEIGHTINGS.get, key="mkt.weighting")
    q1, q2, q3, q4 = st.columns(4)
    q1.selectbox("Expected return (drift)", list(S.DRIFTS), format_func=S.DRIFTS.get, key="mkt.drift")
    if st.session_state["mkt.drift"] == "custom":
        q1.slider("Custom annual return (%)", -20.0, 40.0, step=0.5, key="mkt.custom_ret")
    q2.selectbox("Risk estimator", list(S.VOL_ESTIMATORS), format_func=S.VOL_ESTIMATORS.get, key="mkt.vol")
    if st.session_state["mkt.vol"] == "ewma":
        q2.slider("EWMA decay λ", 0.80, 0.99, step=0.01, key="mkt.lam")
    q3.selectbox("Rebalancing", list(S.REBALANCE), format_func=S.REBALANCE.get, key="mkt.rebalance")
    q4.slider("VaR / CVaR confidence", 0.90, 0.99, step=0.01, key="mkt.conf", format="%.2f")
    s1, s2, s3 = st.columns([2, 2, 1], vertical_alignment="bottom")
    s1.number_input("Initial investment (USD)", 1_000, 1_000_000_000, step=10_000, key="mkt.init")
    s2.number_input("Random seed (same seed = same result)", 0, 99_999, key="mkt.seed")
    s3.button("Reset settings", key="mkt.reset_params", icon=":material/restart_alt:", on_click=_reset, args=(list(PARAM_DEF),), width="stretch")

cfg = S.SimConfig(horizon_days=int(st.session_state["mkt.horizon"]), n_paths=int(st.session_state["mkt.paths"]), method=st.session_state["mkt.method"],
                  drift=st.session_state["mkt.drift"], custom_annual_return=st.session_state["mkt.custom_ret"] / 100, vol_estimator=st.session_state["mkt.vol"],
                  ewma_lambda=float(st.session_state["mkt.lam"]), initial_value=float(st.session_state["mkt.init"]), weighting=st.session_state["mkt.weighting"],
                  rebalance=st.session_state["mkt.rebalance"], confidence=float(st.session_state["mkt.conf"]), seed=int(st.session_state["mkt.seed"]))
range_error, start, end = "", None, None
try:
    start, end = D.resolve_range(st.session_state["mkt.range"], custom=custom)
except ValueError as exc:
    range_error = str(exc)

# ------------------------------------------------------------------ live snapshot
ui.section("3 · Live market snapshot", "Latest prices for the selected companies (USD; Yahoo Finance quotes can be delayed up to 15 minutes).")
if not sel:
    ui.empty_state("No companies selected", "Pick at least one company above.")
else:
    t1, t2 = st.columns([1, 1], vertical_alignment="center")
    auto = t1.toggle("Auto-refresh every 60 s", key="mkt.auto", disabled=demo)
    if t2.button("Refresh now", key="mkt.refresh", icon=":material/refresh:"):
        _recent.clear(); _bundle.clear()

    @st.fragment(run_every=60 if auto else None)
    def _tape(tickers: tuple):
        try:
            with st.spinner("Fetching live prices…"):
                rb = _recent(tickers, demo)
        except D.MarketDataError as exc:
            ui.callout("err", "Live prices unavailable", f"{exc}. The simulation below can still run if the history download succeeds; otherwise use Demo mode.")
            state.notify("warn", f"Live market data unavailable: {str(exc)[:80]}")
            return
        q = D.quote_table(rb.prices_usd, uni[uni["ticker"].isin(rb.prices_usd.columns)])
        if rb.is_synthetic:
            ui.badges([("SYNTHETIC demo data", "warn")])
        else:
            ui.badges([("Live", "ok"), (f"Updated {rb.fetched_utc}", "info"), (f"{len(q)} of {len(tickers)} companies priced", "info")])
        if rb.missing:
            with st.expander(f"{len(rb.missing)} company(ies) could not be priced"):
                st.dataframe(pd.DataFrame({"Ticker": list(rb.missing), "Reason": list(rb.missing.values())}), hide_index=True, width="stretch")
        st.plotly_chart(MC.fig_movers(q, "chg_1d", "Latest daily change — biggest movers in the selection"), width="stretch")
        st.dataframe(q[["rank", "name", "ticker", "country", "sector", "price_usd", "chg_1d", "mcap_usd_bn"]].rename(columns={
            "rank": "Rank", "name": "Company", "ticker": "Ticker", "country": "Country", "sector": "Sector", "price_usd": "Price (USD)",
            "chg_1d": "1-day", "mcap_usd_bn": f"Ref. cap (USD bn, {U.UNIVERSE_AS_OF})"}), hide_index=True, width="stretch",
            column_config={"Price (USD)": st.column_config.NumberColumn(format="%.2f"), "1-day": st.column_config.NumberColumn(format="percent")})

    _tape(tuple(sel))

# ------------------------------------------------------------------ 4 run
ui.section("4 · Run simulation", "Checks run first; the button is disabled while an error remains.")
errors, warns = [], []
if range_error:
    errors.append(range_error)
if not sel:
    errors.append("Select at least one company.")
if start and sel:
    est_obs = int(np.busday_count(start, end) * 0.95)
    e_, w_ = S.validate(cfg, len(sel), est_obs)
    errors += e_; warns += w_
for e in errors:
    ui.callout("err", "Fix before running", e)
for w in warns:
    ui.callout("warn", "Heads-up", w)
if not errors:
    st.caption(f":material/check_circle: {len(sel)} companies · {st.session_state['mkt.range']} history · {cfg.n_paths:,} paths × {cfg.horizon_days} days · {S.METHODS[cfg.method]}")
run_key = (tuple(sel), start, end, demo, cfg)

if st.button("Run simulation", type="primary", icon=":material/play_arrow:", disabled=bool(errors), key="mkt.run"):
    bar = st.progress(0.0, text="Starting…")
    with st.status("Running simulation…", expanded=True) as status:
        try:
            st.write(f"Downloading {'synthetic' if demo else 'live'} prices for {len(sel)} companies")
            bar.progress(0.1, text="Downloading prices…")
            bundle = _bundle(tuple(sel), start.isoformat(), end.isoformat(), demo)
            rets = bundle.returns
            used = uni[uni["ticker"].isin(rets.columns)].set_index("ticker").loc[list(rets.columns)].reset_index()
            e2, _ = S.validate(cfg, rets.shape[1], len(rets))
            if e2:
                raise ValueError(" ".join(e2))
            st.write(f"{rets.shape[1]} companies aligned over {len(rets)} trading days" + (f"; {len(bundle.missing)} excluded" if bundle.missing else ""))
            w = S.portfolio_weights(cfg.weighting, used["mcap_usd_bn"].to_numpy(), rets.std().to_numpy())
            res = S.simulate(rets, w, cfg, lambda f, m: bar.progress(0.15 + 0.85 * f, text=m))
            st.session_state["mkt.result"] = {"key": run_key, "res": res, "bundle": bundle, "used": used, "corr": rets.corr()}
            state.log_activity("simulation", f"Market simulation · {rets.shape[1]} companies", f"{cfg.horizon_days}d · {cfg.n_paths:,} paths · VaR {res.summary['var_pct']:.1%}")
            state.log_activity("portfolio", f"Portfolio of {rets.shape[1]} companies", f"{st.session_state['mkt.range']} history · {S.WEIGHTINGS[cfg.weighting]}")
            status.update(label="Simulation complete", state="complete", expanded=False)
        except D.MarketDataError as exc:
            status.update(label="Price download failed", state="error")
            ui.callout("err", "Could not get prices", f"{exc}. Try Refresh, a different time range or fewer companies — or switch to Demo mode to explore the page.")
            state.notify("err", "Market simulation: price download failed.")
        except Exception as exc:  # noqa: BLE001
            status.update(label="Simulation failed", state="error")
            ui.callout("err", "Simulation failed", f"{type(exc).__name__}: {str(exc)[:240]}")

# ------------------------------------------------------------------ 5 results
ui.section("5 · Results")
out = st.session_state.get("mkt.result")
if out is None:
    ui.empty_state("No results yet", "Choose companies, a time range and settings, then press **Run simulation**.")
    ui.disclaimer()
    st.stop()
res, bundle, used, corr = out["res"], out["bundle"], out["used"], out["corr"]
sm = res.summary
if out["key"] != run_key:
    ui.callout("warn", "Settings changed since the last run", "The results below belong to the previous selection or settings. Press **Run simulation** to refresh them.")
if bundle.is_synthetic:
    ui.callout("warn", "These results use synthetic demo data", "Not market prices — do not interpret them as real risk.")
else:
    ui.badges([("Live data", "ok"), (f"Fetched {bundle.fetched_utc}", "info"), (f"{bundle.start:%d %b %Y} → {bundle.end:%d %b %Y}", "info"),
               (f"{len(used)} companies", "info")])
if bundle.missing:
    with st.expander(f"{len(bundle.missing)} company(ies) were excluded from this run"):
        st.dataframe(pd.DataFrame({"Ticker": list(bundle.missing), "Reason": list(bundle.missing.values())}), hide_index=True, width="stretch")
v0 = res.cfg.initial_value
ui.kpis([("Expected value", ui.money(sm["expected_value"]), f"{sm['expected_return']:+.1%} over {sm['horizon_days']} days", "acc"),
         ("Median value", ui.money(sm["median_value"]), f"5–95%: {ui.money(sm['p5_value'])} – {ui.money(sm['p95_value'])}", ""),
         (f"VaR {sm['confidence']:.0%}", ui.money(sm["var_value"]), f"{sm['var_pct']:.1%} of capital", "bear"),
         (f"CVaR {sm['confidence']:.0%}", ui.money(sm["cvar_value"]), "average loss beyond VaR", "bear"),
         ("Chance of loss", f"{sm['prob_loss']:.0%}", "paths ending below start", "stag")])
ui.callout("plain", "In plain language",
           f"Across {sm['n_paths']:,} simulated futures, the portfolio ends between **{ui.money(sm['p5_value'])}** and **{ui.money(sm['p95_value'])}** in 90% of them. "
           f"In {sm['prob_loss']:.0%} of futures it ends below the {ui.money(v0)} invested; in the worst {1 - sm['confidence']:.0%} you would lose at least **{ui.money(sm['var_value'])}**.")
label_of = dict(zip(used["ticker"], used["name"]))
assets = res.assets.assign(label=lambda d: d["ticker"].map(label_of))
tabs = st.tabs(["Projection", "Distribution & risk", "Companies", "Correlation", "Export"])
with tabs[0]:
    st.plotly_chart(MC.fig_fan(res.percentiles, v0, f"Simulated portfolio value — {S.METHODS[res.cfg.method]}, {sm['n_paths']:,} paths (USD)"), width="stretch")
    st.plotly_chart(MC.fig_backtest(res.backtest), width="stretch")
with tabs[1]:
    c1, c2 = st.columns(2)
    c1.plotly_chart(MC.fig_terminal(res.terminal, v0, sm["var_value"], sm["confidence"]), width="stretch")
    c2.plotly_chart(MC.fig_risk_share(assets), width="stretch")
    st.dataframe(pd.DataFrame({"Statistic": ["Annualised expected return", "Model portfolio volatility (annual)", "Median max drawdown", "Worst-5% max drawdown"],
                               "Value": [f"{sm['annualised_expected_return']:.1%}", f"{sm['ann_vol_model']:.1%}", f"{sm['median_max_drawdown']:.1%}", f"{sm['p95_worst_drawdown']:.1%}"]}),
                 hide_index=True, width="stretch")
with tabs[2]:
    q = D.quote_table(bundle.prices_usd, used)
    tbl = q.merge(assets[["ticker", "weight", "ann_return_hist", "sharpe_hist", "max_drawdown_hist", "risk_contribution"]], on="ticker")
    tbl = tbl[["rank", "name", "ticker", "country", "sector", "weight", "price_usd", "chg_1d", "chg_period", "ann_return_hist", "vol_ann", "sharpe_hist", "max_drawdown_hist", "risk_contribution"]]
    tbl.columns = ["Rank", "Company", "Ticker", "Country", "Sector", "Weight", "Price (USD)", "1-day", "Window change", "Ann. return", "Ann. vol", "Sharpe (rf=0)", "Max drawdown", "Risk share"]
    pc = {c: st.column_config.NumberColumn(format="percent") for c in ["Weight", "1-day", "Window change", "Ann. return", "Ann. vol", "Max drawdown", "Risk share"]}
    st.dataframe(tbl, hide_index=True, width="stretch", column_config={**pc, "Price (USD)": st.column_config.NumberColumn(format="%.2f"),
                                                                       "Sharpe (rf=0)": st.column_config.NumberColumn(format="%.2f")})
with tabs[3]:
    if corr.shape[0] > 1:
        c = corr.rename(index=label_of, columns=label_of) if corr.shape[0] <= 25 else corr
        st.plotly_chart(MC.fig_corr(c), width="stretch")
        st.caption("Exchanges close at different hours, so same-day correlations between regions are understated.")
    else:
        ui.empty_state("Correlation needs at least two companies")
with tabs[4]:
    st.caption("Files are generated from this run only.")
    d1, d2, d3 = st.columns(3)
    log = dict(on_click=state.log_activity, args=("report", "Exported market simulation", "CSV"))
    d1.download_button("Projection percentiles (CSV)", S.result_csv(res), "barrelpulse_market_projection.csv", "text/csv", icon=":material/download:", **log)
    d2.download_button("Companies & risk (CSV)", assets.drop(columns="label").to_csv(index=False).encode(), "barrelpulse_market_companies.csv", "text/csv", icon=":material/download:", **log)
    d3.download_button("Aligned USD prices (CSV)", bundle.prices_usd.to_csv().encode(), "barrelpulse_market_prices.csv", "text/csv", icon=":material/download:", **log)
ui.callout("note", "How to read this",
           "Simulations resample or extend **past** behaviour; they are not forecasts. Historical drift from a short window is noisy, volatility changes over time, "
           "and daily-return models understate extreme events. Prices of non-USD listings are converted with Yahoo FX rates; some companies are represented by US-listed shares (ADRs).")
ui.disclaimer()
