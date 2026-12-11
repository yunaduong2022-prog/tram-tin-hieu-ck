# MIN Trading V3.0.6.7.1
- Fix StreamlitValueAssignmentNotAllowedError: reset buttons no longer use min302_ persistence namespace; ignore legacy reset keys.
- Reset selections via on_click before widget recreation, not via assigning button state.
- EOD D/W/M defaults match screenshot: Dual Ichimoku, Giá MA (D/W/M), Khối lượng, RS vs VNINDEX, RSI. Existing selections remain until reset. Other chart modes and Livestream defaults remain unchanged.
- Keep V3.0.6.7 research, scrollZoom and mobile scroll behavior unchanged. No FA/TA/backtest logic changes.
- CI tests real Streamlit AppTest initial run, rerun and repeated reset for EOD/1H/DNSE; confirm browser after merge.
