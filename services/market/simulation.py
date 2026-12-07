"""Monte-Carlo portfolio simulation on historical daily log returns. Pure NumPy/pandas; seeded and reproducible.

Methods
* ``gbm``       correlated geometric Brownian motion (multivariate normal log returns, Cholesky of the estimated covariance).
* ``bootstrap`` resamples whole historical days (keeps cross-sectional correlation and fat tails).
Drift: ``historical`` mean, ``zero`` expected simple return, or a ``custom`` annual expected return.
Rebalancing: ``daily`` (constant weights) or ``none`` (buy-and-hold, weights drift).
Statistics describe a model of the past; they are not forecasts or advice.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Optional

import numpy as np
import pandas as pd

TRADING_DAYS = 252
METHODS = {"gbm": "Correlated GBM", "bootstrap": "Historical bootstrap"}
DRIFTS = {"historical": "Historical mean", "zero": "Zero expected return", "custom": "Custom annual return"}
WEIGHTINGS = {"equal": "Equal weight", "market_cap": "Market-cap weight (reference)", "inverse_vol": "Inverse volatility"}
REBALANCE = {"daily": "Daily (constant weights)", "none": "None (buy & hold)"}
VOL_ESTIMATORS = {"sample": "Sample covariance", "ewma": "EWMA (recent-weighted)"}
MAX_PATH_CELLS = 8_000_000          # n_paths * (horizon + 1)
MAX_COMPUTE = 6e10                  # n_paths * horizon * n_assets**2  (keeps a run to a few seconds)


@dataclass(frozen=True)
class SimConfig:
    horizon_days: int = 252
    n_paths: int = 5000
    method: str = "gbm"
    drift: str = "historical"
    custom_annual_return: float = 0.07
    vol_estimator: str = "sample"
    ewma_lambda: float = 0.94
    initial_value: float = 100_000.0
    weighting: str = "equal"
    rebalance: str = "daily"
    confidence: float = 0.95
    seed: int = 42


@dataclass
class SimResult:
    paths: np.ndarray                      # (n_paths, horizon+1) portfolio value
    weights: pd.Series
    summary: dict
    percentiles: pd.DataFrame              # per step: p5, p25, p50, p75, p95
    assets: pd.DataFrame                   # per-asset historical stats + risk contribution
    terminal: np.ndarray
    backtest: pd.Series                    # historical value of the same weights over the lookback window
    cfg: SimConfig = field(default_factory=SimConfig)


def validate(cfg: SimConfig, n_assets: int, n_obs: int) -> tuple[list, list]:
    """(errors, warnings). Errors block a run."""
    e, w = [], []
    if n_assets < 1:
        e.append("Select at least one company.")
    if not 5 <= cfg.horizon_days <= 1260:
        e.append("Horizon must be between 5 and 1,260 trading days.")
    if not 500 <= cfg.n_paths <= 20_000:
        e.append("Number of paths must be between 500 and 20,000.")
    if not 0.80 <= cfg.confidence <= 0.999:
        e.append("Confidence level must be between 80% and 99.9%.")
    if cfg.initial_value <= 0:
        e.append("Initial investment must be positive.")
    if not 0.5 <= cfg.ewma_lambda < 1:
        e.append("EWMA decay must be in [0.5, 1).")
    if cfg.method not in METHODS or cfg.drift not in DRIFTS or cfg.weighting not in WEIGHTINGS or cfg.rebalance not in REBALANCE:
        e.append("Unknown simulation option.")
    if n_obs < MIN_OBS:
        e.append(f"Only {n_obs} daily returns in this window; at least {MIN_OBS} are needed. Choose a longer time range.")
    if cfg.n_paths * (cfg.horizon_days + 1) > MAX_PATH_CELLS:
        e.append("Paths × horizon is too large — reduce the number of paths or the horizon.")
    elif cfg.n_paths * cfg.horizon_days * max(n_assets, 1) ** 2 > MAX_COMPUTE:
        e.append("This run would be too slow — reduce paths, horizon or the number of companies.")
    if not e and n_assets > 1 and n_obs < 2 * n_assets:
        w.append(f"{n_obs} observations for {n_assets} companies: the covariance is noisy. Use a longer range or fewer companies.")
    if cfg.drift == "historical" and n_obs < 252:
        w.append("Historical drift from under a year of data is very noisy; consider zero or custom drift.")
    if n_assets == 1:
        w.append("A single company is not a portfolio — results show that one stock's risk.")
    return e, w


MIN_OBS = 60


def portfolio_weights(kind: str, mcaps: np.ndarray, vols: np.ndarray) -> np.ndarray:
    n = len(mcaps)
    if kind == "market_cap":
        w = np.asarray(mcaps, float)
    elif kind == "inverse_vol":
        w = 1.0 / np.maximum(np.asarray(vols, float), 1e-9)
    else:
        w = np.ones(n)
    return w / w.sum()


def estimate(returns: pd.DataFrame, cfg: SimConfig) -> tuple[np.ndarray, np.ndarray]:
    """Daily mean and covariance of log returns."""
    x = returns.to_numpy()
    mu = x.mean(0)
    if cfg.vol_estimator == "ewma":
        lam = cfg.ewma_lambda
        wts = lam ** np.arange(len(x))[::-1]
        wts /= wts.sum()
        d = x - (wts[:, None] * x).sum(0)
        cov = (wts[:, None] * d).T @ d
    else:
        cov = np.atleast_2d(np.cov(x, rowvar=False))
    return mu, cov


def nearest_psd(cov: np.ndarray, eps: float = 1e-12) -> np.ndarray:
    cov = (cov + cov.T) / 2
    vals, vecs = np.linalg.eigh(cov)
    vals = np.clip(vals, eps, None)
    return (vecs * vals) @ vecs.T


def target_log_drift(mu: np.ndarray, cov: np.ndarray, cfg: SimConfig) -> np.ndarray:
    if cfg.drift == "historical":
        return mu
    ann = 0.0 if cfg.drift == "zero" else cfg.custom_annual_return
    return np.log1p(ann) / TRADING_DAYS - 0.5 * np.diag(cov)


def _chunk_returns(rng, n, h, m, L, mu_t, hist, cfg, centred):
    if cfg.method == "bootstrap":
        idx = rng.integers(0, len(hist), size=(n, h))
        return centred[idx] + mu_t
    z = rng.standard_normal((n, h, m))
    return mu_t + z @ L.T


def simulate(returns: pd.DataFrame, weights: np.ndarray, cfg: SimConfig,
             progress: Optional[Callable[[float, str], None]] = None) -> SimResult:
    """Run the simulation. ``returns`` are common-window daily log returns (rows = days)."""
    errs, _ = validate(cfg, returns.shape[1], len(returns))
    if errs:
        raise ValueError(" ".join(errs))
    w = np.asarray(weights, float)
    if w.shape != (returns.shape[1],) or not np.isclose(w.sum(), 1.0):
        raise ValueError("Weights must have one entry per company and sum to 1.")
    say = progress or (lambda f, m: None)
    rng = np.random.default_rng(cfg.seed)
    say(0.05, "Estimating drift and covariance")
    mu, cov = estimate(returns, cfg)
    cov = nearest_psd(cov)
    L = np.linalg.cholesky(cov + 1e-14 * np.eye(len(cov)))
    mu_t = target_log_drift(mu, cov, cfg)
    hist = returns.to_numpy()
    centred = hist - mu
    n_assets, h = hist.shape[1], cfg.horizon_days
    paths = np.empty((cfg.n_paths, h + 1))
    paths[:, 0] = cfg.initial_value
    chunk = max(1, int(4_000_000 // (h * n_assets)))
    done = 0
    while done < cfg.n_paths:
        n = min(chunk, cfg.n_paths - done)
        r = _chunk_returns(rng, n, h, n_assets, L, mu_t, hist, cfg, centred)
        if cfg.rebalance == "daily":
            pr = (np.expm1(r) @ w)
            paths[done:done + n, 1:] = cfg.initial_value * np.cumprod(1 + pr, axis=1)
        else:
            paths[done:done + n, 1:] = cfg.initial_value * (np.exp(np.cumsum(r, axis=1)) @ w)
        done += n
        say(0.1 + 0.75 * done / cfg.n_paths, f"Simulated {done:,} of {cfg.n_paths:,} paths")
    say(0.9, "Computing risk statistics")
    term = paths[:, -1]
    ret = term / cfg.initial_value - 1
    q = np.quantile(ret, 1 - cfg.confidence)
    tail = ret[ret <= q]
    dd = (paths / np.maximum.accumulate(paths, axis=1) - 1).min(axis=1)
    years = h / TRADING_DAYS
    port_var = float(w @ cov @ w)
    rc = w * (cov @ w) / port_var if port_var > 0 else np.full(n_assets, 1 / n_assets)
    summary = {
        "expected_value": float(term.mean()), "median_value": float(np.median(term)),
        "expected_return": float(ret.mean()), "annualised_expected_return": float((term.mean() / cfg.initial_value) ** (1 / years) - 1),
        "p5_value": float(np.quantile(term, 0.05)), "p95_value": float(np.quantile(term, 0.95)),
        "var_pct": float(-q), "var_value": float(-q * cfg.initial_value),
        "cvar_pct": float(-tail.mean()) if len(tail) else float(-q), "cvar_value": float(-(tail.mean() if len(tail) else q) * cfg.initial_value),
        "prob_loss": float((term < cfg.initial_value).mean()), "median_max_drawdown": float(np.median(dd)),
        "p95_worst_drawdown": float(np.quantile(dd, 0.05)), "ann_vol_model": float(np.sqrt(port_var * TRADING_DAYS)),
        "confidence": cfg.confidence, "n_paths": cfg.n_paths, "horizon_days": h,
    }
    pct = pd.DataFrame(np.quantile(paths, [0.05, 0.25, 0.5, 0.75, 0.95], axis=0).T, columns=["p5", "p25", "p50", "p75", "p95"])
    simple = np.expm1(hist)
    bt = pd.Series(cfg.initial_value * np.cumprod(1 + simple @ w), index=returns.index, name="Backtest (same weights)")
    ann_ret = hist.mean(0) * TRADING_DAYS
    ann_vol = hist.std(0, ddof=1) * np.sqrt(TRADING_DAYS) if len(hist) > 1 else np.zeros(n_assets)
    cum = np.exp(np.cumsum(hist, axis=0))
    mdd = (cum / np.maximum.accumulate(cum, axis=0) - 1).min(0)
    assets = pd.DataFrame({"ticker": list(returns.columns), "weight": w, "ann_return_hist": ann_ret, "ann_vol": ann_vol,
                           "sharpe_hist": np.divide(ann_ret, ann_vol, out=np.zeros(n_assets), where=ann_vol > 0),
                           "max_drawdown_hist": mdd, "risk_contribution": rc})
    say(1.0, "Done")
    return SimResult(paths, pd.Series(w, index=returns.columns), summary, pct, assets, term, bt, cfg)


def result_csv(res: SimResult) -> bytes:
    out = res.percentiles.copy()
    out.insert(0, "day", range(len(out)))
    return out.to_csv(index=False).encode()
