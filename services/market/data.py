"""Live price download, FX conversion and alignment. Providers are injectable so everything is testable offline.

Provider: Yahoo Finance via ``yfinance`` (public, delayed quotes). Failures never raise out of
:func:`load_bundle`; they are collected in ``PriceBundle.missing`` so the UI can say exactly what was excluded.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from typing import Callable, Iterable, Optional

import numpy as np
import pandas as pd

Downloader = Callable[[list, date, date], pd.DataFrame]

TIME_RANGES = {"1M": 31, "3M": 92, "6M": 183, "1Y": 365, "2Y": 730, "3Y": 1096, "5Y": 1826, "10Y": 3652}
RANGE_LABELS = [*TIME_RANGES, "YTD", "Custom"]
MIN_OBS = 60            # daily returns needed for a meaningful covariance
MIN_COVERAGE = 0.80     # share of the window a ticker must cover to be kept
FFILL_LIMIT = 5         # bridge holidays / differing exchange calendars


class MarketDataError(Exception):
    """A provider could not supply data (message is user-readable)."""


def resolve_range(label: str, today: Optional[date] = None, custom: Optional[tuple] = None) -> tuple[date, date]:
    today = today or date.today()
    if label == "Custom":
        if not custom or len(custom) != 2:
            raise ValueError("Pick both a start and an end date.")
        start, end = custom
    elif label == "YTD":
        start, end = date(today.year, 1, 1), today
    elif label in TIME_RANGES:
        start, end = today - timedelta(days=TIME_RANGES[label]), today
    else:
        raise ValueError(f"Unknown time range {label!r}")
    if start >= end:
        raise ValueError("Start date must be before end date.")
    if end > today:
        raise ValueError("End date cannot be in the future.")
    return start, end


def yahoo_download(tickers: list, start: date, end: date) -> pd.DataFrame:
    """Adjusted daily closes, one column per ticker (local currency)."""
    try:
        import yfinance as yf
        raw = yf.download(list(tickers), start=start.isoformat(), end=(end + timedelta(days=1)).isoformat(), interval="1d",
                          auto_adjust=True, progress=False, threads=True, timeout=25)
    except Exception as exc:  # noqa: BLE001
        raise MarketDataError(f"Yahoo Finance unreachable ({type(exc).__name__})") from exc
    if raw is None or raw.empty or "Close" not in raw:
        raise MarketDataError("Yahoo Finance returned no data")
    close = raw["Close"]
    if isinstance(close, pd.Series):
        close = close.to_frame(tickers[0])
    elif len(tickers) == 1 and close.shape[1] == 1:
        close.columns = [tickers[0]]
    close = close.apply(pd.to_numeric, errors="coerce")
    close.index = pd.to_datetime(close.index).tz_localize(None)
    return close.sort_index()


def _fx_symbol(ccy: str) -> str:
    return f"{ccy}USD=X"


def fetch_fx(currencies: Iterable[str], start: date, end: date, downloader: Downloader = yahoo_download) -> pd.DataFrame:
    """USD per one unit of each non-USD currency (columns = currency codes). Currencies that fail are omitted."""
    ccys = sorted({c for c in currencies if c and c != "USD"})
    if not ccys:
        return pd.DataFrame()
    try:
        raw = downloader([_fx_symbol(c) for c in ccys], start, end)
    except MarketDataError:
        return pd.DataFrame()
    out = {c: raw[_fx_symbol(c)] for c in ccys if _fx_symbol(c) in raw and raw[_fx_symbol(c)].notna().sum() > 5}
    return pd.DataFrame(out)


@dataclass
class PriceBundle:
    prices_usd: pd.DataFrame                       # aligned daily closes in USD
    missing: dict = field(default_factory=dict)    # ticker -> reason it was excluded
    source: str = "Yahoo Finance"
    fetched_utc: str = ""
    is_synthetic: bool = False
    start: Optional[date] = None
    end: Optional[date] = None

    @property
    def returns(self) -> pd.DataFrame:
        """Daily log returns on the common window (every column has data on every row)."""
        return np.log(self.prices_usd).diff().dropna(how="any")


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def align_prices(local: pd.DataFrame, meta: pd.DataFrame, fx: pd.DataFrame, start: date, end: date) -> tuple[pd.DataFrame, dict]:
    """Convert to USD, bridge calendar gaps, drop thin series. Returns (prices_usd, missing)."""
    missing: dict = {}
    cols = {}
    ccy = dict(zip(meta["ticker"], meta["currency"]))
    for t in meta["ticker"]:
        if t not in local or local[t].dropna().empty:
            missing[t] = "no data from provider"
            continue
        s = local[t]
        c = ccy.get(t, "USD")
        if c != "USD":
            if c not in fx:
                missing[t] = f"no {c}→USD FX rate"
                continue
            s = s * fx[c].reindex(s.index.union(fx.index)).ffill().reindex(s.index)
        cols[t] = s
    if not cols:
        return pd.DataFrame(), missing
    df = pd.DataFrame(cols).sort_index().ffill(limit=FFILL_LIMIT)
    df = df[df.index.map(lambda d: d.weekday() < 5)]
    n_days = max(len(df), 1)
    for t in list(df.columns):
        cov = df[t].notna().sum() / n_days
        if cov < MIN_COVERAGE:
            missing[t] = f"only {cov:.0%} of the window has data (recent listing or provider gaps)"
            df = df.drop(columns=t)
    df = df.dropna(how="any")                       # common window across all kept tickers
    return df, missing


def load_bundle(meta: pd.DataFrame, start: date, end: date, downloader: Downloader = yahoo_download) -> PriceBundle:
    """Download → FX-convert → align. Raises MarketDataError only if nothing at all could be used."""
    tickers = list(meta["ticker"])
    local = downloader(tickers, start, end)
    fx = fetch_fx(meta["currency"], start, end, downloader)
    prices, missing = align_prices(local, meta, fx, start, end)
    for t in tickers:
        if t not in prices.columns and t not in missing:
            missing[t] = "no data from provider"
    if prices.empty:
        raise MarketDataError("None of the selected companies returned usable prices for this window.")
    return PriceBundle(prices, missing, "Yahoo Finance (delayed)", _now(), False, start, end)


def synthetic_bundle(meta: pd.DataFrame, start: date, end: date, seed: int = 7) -> PriceBundle:
    """CLEARLY LABELLED demo data (correlated GBM). Used only when the user explicitly opts in."""
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range(start, end)
    n = len(meta)
    if len(idx) < 10 or n == 0:
        raise MarketDataError("Window too short for demo data.")
    common = rng.standard_normal((len(idx), 1))
    z = 0.6 * common + 0.8 * rng.standard_normal((len(idx), n))
    vol = rng.uniform(0.012, 0.028, n)
    prices = 100 * np.exp(np.cumsum(0.0003 + z * vol, axis=0))
    return PriceBundle(pd.DataFrame(prices, index=idx, columns=list(meta["ticker"])), {}, "SYNTHETIC demo data — not market prices",
                       _now(), True, start, end)


def quote_table(prices_usd: pd.DataFrame, meta: pd.DataFrame) -> pd.DataFrame:
    """Latest price (USD), 1-day / period change, period volatility and the dated reference market cap."""
    last, prev = prices_usd.iloc[-1], prices_usd.iloc[-2] if len(prices_usd) > 1 else prices_usd.iloc[-1]
    ret = np.log(prices_usd).diff()
    t = pd.DataFrame({"ticker": prices_usd.columns, "price_usd": last.values, "chg_1d": (last / prev - 1).values,
                      "chg_period": (last / prices_usd.iloc[0] - 1).values,
                      "vol_ann": (ret.std() * np.sqrt(252)).values})
    return meta.merge(t, on="ticker", how="inner")
