# V3.0.2.2 responsive technical hotfix
- D/W/M active stock chart header and MA labels use flowing HTML outside Plotly; legend moved under date axis. Plotly export no longer includes the external header. Existing OHLCV traces, formulae, drawing keys, ranges, and engine untouched. 1H/legacy/Live untouched.
- Score renderer in stock_side uses st.html, same computed display and details; no fallback invented scores. Rest of score renderer unchanged.
- Six forecast fields in two columns where forecast is available; missing stays dash. One quick overview in right column.
- Process RSS and post-data RSS both MiB; monitor reports sample at that point in each rerun, not peak. Version label V3.0.2.2.
- Local tests: 41 standard-library regressions; actual EOD engine 3 codes x 3 frames, both short settings; Chromium static rendered component fixture 1600/1280/900/390px. Full app and Streamlit runtime not tested locally (Streamlit unavailable). New CI checks actual isolated Streamlit components in browser with fixture scores; not a complete application E2E test.
- No changes to EOD collection, data, RAM startup architecture, or broker/financial research.
