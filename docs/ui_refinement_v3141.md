# MIN Trading V3.1.4.1 — UI refinement
- EOD plot title contains all seven MA values using the same existing helper as the summary; no MA trace is added. Mobile wraps into two values per row, camera export includes title. Existing missing/partial-period rules retained.
- Peer rank computed on original FA values, competition ranking; display rank uses a dash for missing/median and zero padding only for two-digit or larger groups so text sort remains rank order. Numeric metrics remain numeric, format Styler once with Vietnamese separators and 2 decimal places.
- Compact details CSS, no indicator or backtest changes. Distinguish negative evidence, caution and neutral context from source numeric conditions; no new opinion or FA grade.
- Replace two-bucket pie with stacked HTML revenue bar using same source shares; residual remains residual. Quarterly and cumulative YoY color based on numeric sign. Annual CFO TTM uses gold or red for negative and a hatch to distinguish TTM from fiscal year.
- Version label V3.1.4.1; update only expected version in old navigation smoke and rank display representation in old rank test. New tests preserve data and formatting.
- Do not merge if any required CI fails. Review IDC chart/MA line, peer formatting, FPT/HPG revenue bars, KBC negative TTM, mobile and theme on deployed web.
