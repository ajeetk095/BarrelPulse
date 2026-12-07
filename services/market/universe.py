"""The top-100 global companies universe (dated reference list) and its filters."""
from __future__ import annotations

import os
from typing import Iterable, Optional

import pandas as pd

UNIVERSE_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                             "data", "universe", "global_top100.csv")
UNIVERSE_AS_OF = "31 Mar 2026"
UNIVERSE_SOURCE = "PwC Global Top 100 (S&P Global Market Intelligence)"
REQUIRED = ("rank", "name", "ticker", "country", "sector", "currency", "mcap_usd_bn")
SORT_OPTIONS = {"Rank (market cap)": ("rank", True), "Name (A–Z)": ("name", True),
                "Country (A–Z)": ("country", True), "Sector (A–Z)": ("sector", True),
                "Market cap (low → high)": ("mcap_usd_bn", True)}


def load_universe(path: Optional[str] = None) -> pd.DataFrame:
    df = pd.read_csv(path or UNIVERSE_PATH)
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"Universe file is missing columns: {missing}")
    if df["ticker"].duplicated().any():
        raise ValueError("Universe contains duplicate tickers")
    return df.sort_values("rank").reset_index(drop=True)


def filter_universe(df: pd.DataFrame, countries: Iterable[str] = (), sectors: Iterable[str] = (), query: str = "",
                    sort_by: str = "Rank (market cap)", top_n: Optional[int] = None) -> pd.DataFrame:
    """Empty ``countries`` / ``sectors`` mean "all". ``top_n`` applies after filtering, by rank."""
    out = df
    countries, sectors = list(countries), list(sectors)
    if countries:
        out = out[out["country"].isin(countries)]
    if sectors:
        out = out[out["sector"].isin(sectors)]
    q = (query or "").strip().lower()
    if q:
        out = out[out["name"].str.lower().str.contains(q, regex=False) | out["ticker"].str.lower().str.contains(q, regex=False)]
    out = out.sort_values("rank")
    if top_n:
        out = out.head(int(top_n))
    col, asc = SORT_OPTIONS.get(sort_by, ("rank", True))
    return out.sort_values(col, ascending=asc, kind="stable").reset_index(drop=True)
