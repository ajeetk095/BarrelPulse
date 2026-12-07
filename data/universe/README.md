# Global top-100 universe

`global_top100.csv` — the 100 largest listed companies by market capitalisation.

* **Source:** PwC *Global Top 100 Companies by market capitalisation*, position at **31 March 2026** (data: S&P Global Market Intelligence). Country and sector are PwC's classification (country = domicile as PwC reports it; sectors are GICS).
* **`mcap_usd_bn`** is a *dated reference* value, not a live market cap. The app ranks by it, labels it with its date, and shows live prices next to it.
* **`ticker`** is the Yahoo Finance symbol the app downloads. Where a liquid US listing (ADR / NYSE / Nasdaq) exists it is used so prices are already in USD; otherwise the local listing is used and converted to USD with Yahoo FX rates (`currency` column).
* To refresh: replace the file with the newer PwC / index list keeping the same columns. Tickers that Yahoo cannot serve are reported by the app and excluded from a run — they never break it.
