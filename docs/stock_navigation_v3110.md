# MIN Trading V3.1.1 — Chart & Navigation

Base: V3.1.0 (PR #209, merge 06e2f26). Presentation-only extension.

- D/W/M: short, medium and long technical views shown at the same time. “CÓ THỂ TRADING” means day direction up with no active qualifying setup, not an instruction to enter. Weak/invalid setup overrides the day direction. A WATCH setup shows only the reference activation price. Active setup uses the existing setup entry/stop and 2R/3R levels, never substitutes an independent ATR forecast. Historical setup is not a new order. Stale inputs suppress current conclusions.
- Long-term label is explicitly a technical view with the existing displayed FA and valuation references, not a newly validated overall investment rating. Corporate outlook still requires independently sourced research. No score, setup, engine or backtest formula changed.
- Full-width EOD chart, grouped controls, Gọn/Chuẩn/Đầy đủ presets; Chuẩn retains the five original default indicators. Preserve indicator selections across reruns; preset buttons set state before widgets are built. Existing 1H controls remain separate. Chart name, frame, actual candle date and MIN TRADING are included in the Plotly figure; camera filename is symbol/frame. Existing wheel zoom retained. Chart drawing tools are separate DOM overlays and not guaranteed in Plotly export.
- One-page research with in-page anchor links, dynamic numbering, company/quarter metrics side by side, detailed financial table and charts below. Upcoming events before detailed technical analysis in the regular EOD route, before company research in fallback and 1H. Empty event card hidden. Original thesis text and source warnings retained.
- CFO label clearance, historical valuation comment, Vietnamese format for main price. All data acquisition and FA/TA calculations unchanged. No new corporate source or upstream foreign-flow fix.

## Acceptance
Run exact GitHub workflow `MIN Research V3.1.1 / Chart navigation and horizon view validation`. Require success before merge. Inspect live KBC (WATCH, CÓ THỂ TRADING) and IDC, confirm controls and switching symbol, D/W/M/1H, camera export, wheel zoom, navigation links, CFO label, event visibility, no duplicate stock flow. Check existing score values with V3.1.0.
Local reconstructed baseline has two existing architecture guard failures (RAM, Data Center); those assertions are not weakened. The real upstream baseline previously passed CI; patch checks affected file SHA-256 before any copy. Streamlit runtime and browser/PNG export must be verified in CI/on the deployed app.
