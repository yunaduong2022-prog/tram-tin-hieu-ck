# V3.1.1.2 — Price context only

- Remove the entire short-term trading-plan card from the overview, including entry, invalidation and 2R/3R. Keep the existing helper for backwards compatibility and leave the detailed technical/backtest features unchanged.
- Display price context and two conditional scenarios directly below the horizon views. Only calculation notes are collapsed.
- The caution flag now includes a close slightly above current resistance within the existing ATR/percentage tolerance, even if the separate context state is retest of an older breakout. This is presentation only: `price_context` and its OHLC/pivot thresholds are unchanged.
- Distinguish the current resistance from the older breakout level; use the intermediate level before deeper support when appropriate. Do not present conditional paths as targets or new orders. A range does not prove accumulation.
- No context or invented levels when daily data is missing/stale. Keep the existing FA, TA, signal and backtest rules.
- Update the research version caption to V3.1.1.2.

Scope: selected user request only. Volume-axis, preset styling, macro and foreign-flow ingestion improvements are not included here.

Validation: run all existing research checks plus test_research_v3112.py, foreign-session tests and engine smoke test in CI. Locally reconstructed base has a pre-existing Data Center architecture assertion; actual remote main must pass the install and CI checks. Runtime Streamlit is not installed locally.
