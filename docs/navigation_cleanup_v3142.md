# V3.1.4.2 — Stock navigation cleanup

- Remove only the `Thông tin chung` item from the `Cổ phiếu` submenu.
- Keep the existing per-stock foreign trading section (session, 10/20 sessions, cumulative chart) in `Biểu đồ → Dòng tiền`; do not create another card or change its source.
- Keep the separate `Khối ngoại` and `Tự doanh` tabs and all other routes.
- Preserve legacy overview code and data; its unique fields and full-market general table are no longer accessible through the removed menu item. No new duplicate section is added.
- Existing invalid sub-selection fallback selects `Biểu đồ`.
- Navigation-only patch, not a Streamlit crash hotfix; no application version label, indicators, FA, TA, or backtest changes.
