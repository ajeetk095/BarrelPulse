# User guide

**Layout.** Every page has the same frame: a slim header (logo, page search, notifications, account menu), a navigation-only sidebar, the page (breadcrumb → title → filters/configuration → run → results) and a footer (version, help, support, legal). Page-specific controls live on their page, never in the header or sidebar.

## Pages
* **Home** — overview dashboard: latest oil regime, last portfolio summary, shortcuts, recent activity (this session), alerts and recommendations.
* **Global Market Simulation** — see below.
* **Regime Simulation Lab** — configure data source, time range, splits, HMM and network settings → *Run simulation* (checks first) → 3D regime space, regimes over time, scores, metrics, CSV export.
* **Scenario Explorer · Risk & Robustness** — what-if evidence, Monte-Carlo regime paths, robustness tables.
* **Oil Market Monitor** — daily WTI / VIX / USD from FRED → EIA → Yahoo, plus the model read-out.
* **Data & Splits · Validation · Forecasting · Improvements** — report-configuration pages with the same parameter panels.
* **Contributions · Discussion · Methodology · About** — assessment and background.
* **Settings · Terms & Privacy · Developer Profile** — default data source, cache clearing, key status, legal text, contact form.

## Global Market Simulation
1. **Filter** the 100 largest companies by country, sector, name/ticker search, sort order and top-N by rank; pick the companies for the portfolio (defaults to all matches).
2. **Choose** a time range (1M … 10Y, YTD or custom dates), the data source (*Live – Yahoo Finance* or clearly-labelled *Demo – synthetic*), horizon, number of paths, method (correlated GBM or historical bootstrap), drift, risk estimator (sample or EWMA), weights (equal / market-cap / inverse-vol), rebalancing, confidence level, initial investment and seed.
3. **Live snapshot** — latest USD prices and daily movers for the selection; optional 60-second auto-refresh.
4. **Run** — validation checks → download → align → simulate with a progress bar. Companies Yahoo cannot serve are listed and excluded, never fatal.
5. **Results** — expected/median value, VaR, CVaR, chance of loss, fan chart, backtest, distribution, risk shares, per-company table, correlation heatmap, CSV exports.

Each parameter panel has **Reset**. Results are marked stale when settings change after a run. Nothing here is investment advice.
