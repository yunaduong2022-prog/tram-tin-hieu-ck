# MIN Trading V3.1.5 — Stock Research & Market Intelligence

- Four visible stock submenu items. Keep legacy internal chart/news keys and map historical submenu selections before widget creation. All other main menus unchanged.
- Statistics: reuse sortable legacy tables and per-symbol charts; share industry/exchange/Watchlist filters. Explicit partial 52-week coverage and estimated turnover note. Selected symbol opens existing chart route.
- Flow: share symbol and requested count across foreign/proprietary; existing verified file readers, ranking-only fallback, tables and comparison charts retained. Actual counts displayed, no missing-as-zero; 1/10/20 observation direction is not an entry signal. Cross-source assessment requires aligned coverage, no cross-source summing.
- News: keyword title filters are non-exclusive and not impact forecasts. Retain all three old views and existing source/cache logic; add existing event calendar as a fourth view. No invented events.
- Move price-limit legend below navigation or into chart notes; compact stock top padding. Existing onepage, FA/TA engines, signal/backtest, MA readouts and exports untouched.
- Source preconditions fail closed before writing. Apply to separate worktree, back up edited files and stage only the allowlist. Old navigation tests updated only for the intentional four-menu contract.
- Local reconstructed-source checks are not production runtime checks. CI and manual Streamlit browser acceptance required before/after merge respectively.
