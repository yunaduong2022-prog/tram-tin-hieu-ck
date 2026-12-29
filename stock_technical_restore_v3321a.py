"""Display-only restoration of the existing technical context; no scoring changes."""
from math import isclose
from stock_foundation_v310 import number
from stock_navigation_v311 import trading_rows, horizon_views
from stock_trading_context_v3111 import caution_at_resistance, short_note


def historical_day(daily, code, price, market_day):
    """Permit a dated EOD snapshot only when the displayed quote agrees with the bar."""
    import pandas as pd
    from market_calendar import local_timestamp, calendar_verified, is_trading_day
    try:
        if daily is None or daily.empty or not {'Mã','Ngày','Giá đóng cửa'}.issubset(daily.columns):
            return None
        if not daily['Mã'].astype(str).str.upper().eq(str(code).upper()).all():
            return None
        dates = pd.to_datetime(daily['Ngày'], errors='coerce')
        if dates.isna().any() or dates.duplicated().any() or not dates.is_monotonic_increasing:
            return None
        day = local_timestamp(dates.iloc[-1]).normalize()
        if not calendar_verified(day) or not is_trading_day(day) or day > local_timestamp(market_day).normalize():
            return None
        close, quote = number(daily['Giá đóng cửa'].iloc[-1]), number(price)
        if close is None or quote is None or close <= 0 or quote <= 0 or not isclose(close, quote, rel_tol=1e-6, abs_tol=1e-4):
            return None
        return day.strftime('%d/%m/%Y')
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
        return None


def render_trading(st, frames, ma_states, plan, ctx, *, fresh, historical=None):
    st.markdown('**Kịch bản trading ngắn hạn**')
    if not (fresh or historical):
        st.caption('Chưa đủ dữ liệu Ngày để đánh giá thiết lập trading.')
        return
    if historical:
        st.caption('Tham chiếu lịch sử phiên '+historical+' · Không phải tín hiệu hiện tại.')
    label, _, detail = horizon_views(frames, ma_states, plan, fresh=True, price_ctx=ctx)['Ngắn hạn']
    st.markdown('**'+label+'**')
    st.write(detail)
    if not ctx:
        st.caption('Chưa xác định được vùng hỗ trợ/kháng cự; không xác nhận vị trí tham gia.')
        return
    if caution_at_resistance(ctx) or ctx.get('status') in ('extended','above_unconfirmed'):
        st.warning('Không mua đuổi khi giá sát kháng cự hoặc đỉnh cũ; chờ xác nhận vượt và giữ vùng giá.')
        return
    if label != 'CÓ THỂ TRADING':
        st.caption('Theo dõi phản ứng giá tại các vùng tham chiếu; chưa xác nhận thiết lập trading phù hợp.')
        return
    status, rows = trading_rows(plan, frames, fresh=True)
    st.caption(status)
    for name, value in rows:
        st.write(name+': '+value)
    st.caption('Mốc tham chiếu của thiết lập cũ, không phải lệnh giao dịch mới.')
