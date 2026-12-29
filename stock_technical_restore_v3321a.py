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
    from html import escape
    # Use the existing horizon and trading functions; presentation only.
    parts = ['<div class="min3321a2-trading-title">Kịch bản trading ngắn hạn</div>']
    def add(text, cls='note'):
        parts.append('<div class="min3321a2-trading-'+cls+'">'+escape(str(text))+'</div>')
    def finish():
        st.html("""<style>
.min3321a2-trading{background:linear-gradient(115deg,color-mix(in srgb,var(--accent,#65D9BB) 13%,var(--bg2,#23403F)),var(--card,#243141));border:1px solid var(--line,#39495B);border-left:3px solid var(--accent,#65D9BB);border-radius:8px;padding:12px;margin:8px 0;color:var(--txt,#EAF5F4);overflow-wrap:anywhere}
.min3321a2-trading-title{font-weight:750;color:var(--gold,#B88635);margin-bottom:8px}
.min3321a2-trading-label{font-weight:800;font-size:16px;margin:5px 0}
.min3321a2-trading-note{font-size:12px;line-height:1.5;margin:4px 0}
.min3321a2-trading-warning{font-weight:700;border:1px solid var(--line,#39495B);padding:8px;border-radius:5px;margin:6px 0}
</style><section class="min3321a2-trading">"""+''.join(parts)+'</section>')
    if not (fresh or historical):
        add('Chưa đủ dữ liệu Ngày để đánh giá thiết lập trading.')
        return finish()
    if historical:
        add('Tham chiếu lịch sử phiên '+historical+' · Không phải tín hiệu hiện tại.')
    label, tone, detail = horizon_views(frames, ma_states, plan, fresh=True, price_ctx=ctx)['Ngắn hạn']
    add(label,'label')
    # Tone is the engine's existing presentation classification, not a new signal.
    if tone in ('red','green','amber','gray'):
        parts[-1] = parts[-1].replace('min3321a2-trading-label"','min3321a2-trading-label c-'+tone+'"',1)
    add(detail)
    if not ctx:
        add('Chưa xác định được vùng hỗ trợ/kháng cự; không xác nhận vị trí tham gia.')
        return finish()
    if caution_at_resistance(ctx) or ctx.get('status') in ('extended','above_unconfirmed'):
        add('Không mua đuổi khi giá sát kháng cự hoặc đỉnh cũ; chờ xác nhận vượt và giữ vùng giá.','warning')
        return finish()
    if label != 'CÓ THỂ TRADING':
        add('Theo dõi phản ứng giá tại các vùng tham chiếu; chưa xác nhận thiết lập trading phù hợp.')
        return finish()
    status, rows = trading_rows(plan, frames, fresh=True)
    add(status)
    for name, value in rows:
        add(name+': '+value)
    add('Mốc tham chiếu của thiết lập cũ, không phải lệnh giao dịch mới.')
    return finish()
