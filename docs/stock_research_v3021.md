# MIN Trading V3.0.2.1

Presentation-only patch on V3.0.2. EOD D/W/M chart keeps all indicator layers, tools and chart functions. Right column: D/W/M conclusion, MA states, existing FA/TA/total score block, forecast and nearest actual support/resistance zones. Below: six quick metrics and selectable detail cards. Backtest uses existing stats once for both summary and detail; methods collapsed but retained. RSI/forecast/Wyckoff details retained. Realtime focus IDs preserved. Existing 1H/DNSE and stale chart routes unchanged.

No market data files, research evidence, indicator engines or score computations changed. V3.0.2 research workspace routes and widget keys retained. Existing outer stock tabs still expose market-wide tools and are intentionally not removed. The new layout is not a complete nav consolidation. No actual Cloud RAM measurement or browser screenshot verification. CI includes prior financial regression and three-symbol D/W/M actual-data card smoke test; AppTest only tests representative widget flow, not full live app.

Local validation: 35 standard library tests (24 previous + 11 new), actual EOD VRE/SSI/FPT on 3 timeframes and short toggle both modes.
