"""Global market page: universe filters, data alignment/FX (mocked provider) and the Monte-Carlo engine."""
import os, sys
from datetime import date
import numpy as np, pandas as pd, pytest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from services.market import data as D, simulation as S, universe as U


@pytest.fixture(scope="module")
def uni():
    return U.load_universe()


def test_universe_is_top100_with_unique_tickers(uni):
    assert len(uni) == 100 and uni["ticker"].is_unique and uni["rank"].tolist() == list(range(1, 101))
    assert set(U.REQUIRED) <= set(uni.columns) and uni["mcap_usd_bn"].is_monotonic_decreasing


def test_filters(uni):
    us = U.filter_universe(uni, countries=["United States"])
    assert set(us["country"]) == {"United States"}
    both = U.filter_universe(uni, countries=["Japan", "Germany"], sectors=["Financials"])
    assert set(both["name"]) == {"Mitsubishi UFJ Financial"}
    assert U.filter_universe(uni, query="nvid")["ticker"].tolist() == ["NVDA"]
    assert len(U.filter_universe(uni, top_n=10)) == 10
    assert U.filter_universe(uni, countries=["Nowhere"]).empty
    assert U.filter_universe(uni, top_n=5, sort_by="Name (A–Z)")["name"].is_monotonic_increasing


def test_resolve_range():
    t = date(2026, 12, 4)
    assert D.resolve_range("1Y", t) == (date(2025, 12, 4), t)
    assert D.resolve_range("YTD", t)[0] == date(2026, 1, 1)
    assert D.resolve_range("Custom", t, (date(2026, 1, 1), date(2026, 2, 1))) == (date(2026, 1, 1), date(2026, 2, 1))
    for bad in (("Custom", (date(2026, 2, 1), date(2026, 1, 1))), ("Custom", (date(2026, 1, 1), date(2027, 1, 1))), ("Custom", None), ("9Y", None)):
        with pytest.raises(ValueError):
            D.resolve_range(bad[0], t, bad[1])


def _fake(tickers, start, end, rng=np.random.default_rng(0)):
    idx = pd.bdate_range(start, end)
    out = {}
    for t in tickers:
        if t == "GONE":
            continue
        if t.endswith("USD=X"):
            out[t] = pd.Series(0.5, index=idx)
        elif t == "NEW":
            out[t] = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, .01, 20))), index=idx[-20:])
        else:
            out[t] = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, .01, len(idx)))), index=idx)
    return pd.DataFrame(out)


def test_bundle_converts_fx_and_reports_missing():
    meta = pd.DataFrame({"ticker": ["A", "B", "GONE", "NEW"], "currency": ["USD", "EUR", "USD", "USD"]})
    frames = {}
    def once(tk, a, z):
        frames.setdefault(tuple(tk), _fake(tk, a, z))
        return frames[tuple(tk)]
    b = D.load_bundle(meta, date(2025, 1, 1), date(2026, 1, 1), once)
    assert list(b.prices_usd.columns) == ["A", "B"] and b.prices_usd.notna().all().all()
    assert set(b.missing) == {"GONE", "NEW"} and not b.is_synthetic
    local = frames[("A", "B", "GONE", "NEW")]["B"]
    assert b.prices_usd["B"].iloc[-1] == pytest.approx(local.iloc[-1] * 0.5)


def test_bundle_all_failed_raises():
    meta = pd.DataFrame({"ticker": ["GONE"], "currency": ["USD"]})
    with pytest.raises(D.MarketDataError):
        D.load_bundle(meta, date(2025, 1, 1), date(2026, 1, 1), _fake)


def test_synthetic_is_flagged_and_quotes(uni):
    meta = uni.head(5)
    b = D.synthetic_bundle(meta, date(2025, 1, 1), date(2026, 1, 1))
    assert b.is_synthetic and "SYNTHETIC" in b.source
    q = D.quote_table(b.prices_usd, meta)
    assert len(q) == 5 and {"price_usd", "chg_1d", "vol_ann", "mcap_usd_bn"} <= set(q.columns)


@pytest.fixture(scope="module")
def rets():
    return D.synthetic_bundle(U.load_universe().head(6), date(2024, 1, 1), date(2026, 1, 1)).returns


def test_validation_blocks_bad_inputs():
    e, _ = S.validate(S.SimConfig(horizon_days=1, n_paths=10, confidence=0.5, initial_value=0), 0, 10)
    assert len(e) >= 6
    e, w = S.validate(S.SimConfig(), 5, 300)
    assert not e
    e, _ = S.validate(S.SimConfig(n_paths=20_000, horizon_days=1260), 5, 300)
    assert any("too large" in x for x in e)
    e, _ = S.validate(S.SimConfig(n_paths=5000, horizon_days=1260), 100, 5000)
    assert any("slow" in x for x in e)


@pytest.mark.parametrize("method", ["gbm", "bootstrap"])
@pytest.mark.parametrize("rebalance", ["daily", "none"])
def test_simulation_shapes_and_risk_ordering(rets, method, rebalance):
    cfg = S.SimConfig(horizon_days=60, n_paths=1000, method=method, rebalance=rebalance)
    w = S.portfolio_weights("equal", np.ones(6), np.ones(6))
    r = S.simulate(rets, w, cfg)
    assert r.paths.shape == (1000, 61) and (r.paths[:, 0] == cfg.initial_value).all() and (r.paths > 0).all()
    s = r.summary
    assert s["cvar_pct"] >= s["var_pct"] and 0 <= s["prob_loss"] <= 1 and s["median_max_drawdown"] <= 0
    assert r.assets["risk_contribution"].sum() == pytest.approx(1) and r.percentiles.shape == (61, 5)
    assert (r.percentiles["p5"] <= r.percentiles["p95"]).all()


def test_reproducible_and_seed_sensitive(rets):
    w = np.full(6, 1 / 6)
    a = S.simulate(rets, w, S.SimConfig(n_paths=500, horizon_days=30, seed=1)).terminal
    b = S.simulate(rets, w, S.SimConfig(n_paths=500, horizon_days=30, seed=1)).terminal
    c = S.simulate(rets, w, S.SimConfig(n_paths=500, horizon_days=30, seed=2)).terminal
    assert (a == b).all() and not (a == c).all()


def test_zero_drift_mean_near_start_and_custom_drift_higher(rets):
    w = np.full(6, 1 / 6)
    z = S.simulate(rets, w, S.SimConfig(n_paths=8000, horizon_days=252, drift="zero")).summary["expected_value"]
    c = S.simulate(rets, w, S.SimConfig(n_paths=8000, horizon_days=252, drift="custom", custom_annual_return=0.2)).summary["expected_value"]
    assert z == pytest.approx(100_000, rel=0.05) and c > z * 1.1


def test_weights_and_psd_and_progress(rets):
    assert S.portfolio_weights("market_cap", np.array([3., 1.]), np.ones(2)) == pytest.approx([.75, .25])
    assert S.portfolio_weights("inverse_vol", np.ones(2), np.array([.1, .3])) == pytest.approx([.75, .25])
    bad = np.array([[1, 2], [2, 1.]])
    assert np.linalg.eigvalsh(S.nearest_psd(bad)).min() > 0
    seen = []
    S.simulate(rets, np.full(6, 1 / 6), S.SimConfig(n_paths=500, horizon_days=20), lambda f, m: seen.append(f))
    assert seen[0] < seen[-1] == 1.0
    with pytest.raises(ValueError):
        S.simulate(rets, np.full(6, 0.5), S.SimConfig(n_paths=500, horizon_days=20))


def test_ewma_estimator_runs(rets):
    r = S.simulate(rets, np.full(6, 1 / 6), S.SimConfig(n_paths=500, horizon_days=20, vol_estimator="ewma"))
    assert r.summary["ann_vol_model"] > 0
