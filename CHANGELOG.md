# Changelog
## 4.0.1 — Charts
* All 3D charts converted to 2D (regime space scatter, probability heat-maps, Monte-Carlo heat-map and path lines). Nothing else changed.
## 4.0.0 — Refactor, UI/UX overhaul, Global Market Simulation
* **New page — Global Market Simulation:** top-100 companies (PwC / S&P Global, 31 Mar 2026) · filters by country, sector, search, sort, top-N · time ranges 1M–10Y/YTD/custom · live Yahoo prices with FX → USD · correlated-GBM or bootstrap Monte-Carlo · VaR / CVaR / drawdown / risk shares · CSV exports · optional demo mode (labelled synthetic).
* **Structure:** new `ui/` (design system, components, controls, header/footer, navigation registry) and `services/market/` packages; `core/ui_components.py` and `core/gwp3_ui.py` replaced by `ui/`; removed `archive/draft_v0` and ~350 lines of unused GWP2 chart builders.
* **Design system:** one token set (`core.config.THEME`) drives charts and CSS; single accent; consistent spacing/radius/shadow; no external font import.
* **Shell:** global header (logo, page search, notifications, account menu), navigation-only sidebar grouped into Overview / Simulation / Analytics / Research / Account, footer with version, help, support, legal.
* **Home:** now an overview dashboard (hero, KPIs, portfolio summary, explore cards, recent activity, insights). Regime simulation moved fully to the Simulation Lab with configuration → checks → *Run* → results.
* **UX:** breadcrumbs, empty/loading/error states, stale-result warnings, session activity feed and notifications, Settings and Terms & Privacy pages, focus rings, reduced-motion support, ARIA roles.
* **Performance:** live tape in a fragment (no full-page reruns), cached downloads, heavy 3D chart removed from Home.
## 3.0.0 — GWP3
* Stand-alone GWP3 app: 14 pages, colourful dark theme, 3D charts (regime space, probability surfaces, Monte-Carlo surface/paths, accuracy sweep).
* Live layer: FRED (CSV or API key), EIA (API key), Yahoo Finance with ordered fallbacks and visible provenance; offline fallback to the bundled snapshot.
* Parameter panels with per-page reset on every analytical page; Simulation Lab, Scenario Explorer, Risk & Robustness.
* Pipeline: chronological 80/10/10, train-only fits, validation-only selection, baselines, K2/BDeu (checked against pgmpy), seeded hill climbing, causal labels, lagged evidence.
* Docs: errata, requirement matrix, security audit, testing report, deployment guide.
