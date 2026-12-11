# MIN Trading V3.1.2 — Company & Sector Research

Read-only research and layout changes based on V3.1.1.2. No changes to engine.py, FA weights, signal rules, backtest calculations, or order logic.

- The horizon cards remain compact; price context uses the full width below the score row. No entry/stop/2R/3R card on the overview. Existing technical details and backtest remain available.
- EOD stock chart: price area 480 px (330 mobile), volume 100 px (82 mobile), other subpanels 115 px (100 mobile). Height increases with additional panels. Volume range begins at zero and is fixed vertically, while time zoom remains available. The existing make_chart function is unchanged. Plotly traces and data preserved; browser drawing/zoom/export need acceptance. Current preset indicated by check mark and text; interval selector placed above chart in the regular EOD path.
- One jump bar above summary; legacy stock sub-tabs retained to prevent loss of functionality. Sticky navigation not implemented; verify jump links in browser.
- IDC structured profile extracted from existing dated IDICO disclosure; FPT and HPG revenue mix from existing dated profiles. Remainder is arithmetic complement, not a new reported segment. No new profile facts for KBC/MBB where not supported.
- Same-period YTD from published individual quarters, no partial sums or future publications; no YoY on nonpositive prior base. Quarter vs YTD descriptive interpretation, not forecasts. Financial table moved into details. Existing source histories retained.
- Seasonality chart uses existing valid-year filter, no general assumption Q4 is the highest. Macro snapshot reads existing macro_vn.csv with observation date, source and stale flags; no new collector, no claim of corporate borrowing rates, no historical point-in-time macro dataset. Qualitative industry channels are not causal forecasts. FDI not supplied in this source; not invented.
- Automatically summarize supported company facts and monitoring items separately from manual thesis; preserve original text, surface review flags, and keep exports of original manual content. No auto-approved research.
- Valuation detailed source table collapsed; existing verified and manual broker targets remain separate. Peer comparisons use existing FA cohort, not a new universe; compact table at most 8 columns, detail retains all columns. BDS peer context notes ROE/ROA/debt relative to selected cohort.
- CFO commentary uses matched TTM profit and cash flow; foreign daily bars plus cumulative line only when all sessions available, with separate axes. No missing-session zeros.

Not included: new broker reports, new FDI feeds, full corporate profiles for all tickers, quantitative rate sensitivity, new peer data, full historical ratio trends, sticky navigation, changes to foreign collector. Existing advanced pages preserved. No changes to data files or authored Markdown.

Test on actual main through GitHub Actions. Source reconstruction from previous payloads has an existing failing Data Center test; do not bypass it. Local runtime lacks Streamlit. Installer verifies exact normalized hashes and backs up old files before working on a separate validation branch.
