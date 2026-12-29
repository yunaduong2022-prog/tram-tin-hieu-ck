"""Presentation-only controls for the existing stock chart routes."""
from html import escape
from math import isfinite
import re

TIMEFRAMES = ('1H', 'D', 'W', 'M')
COMPACT_LAYERS = ('Dual Ichimoku', 'Khối lượng')


def tf_label(tf):
    return {'1H': '1h', 'D': 'D', 'W': 'W', 'M': 'M'}[tf]


def compact_defaults(options):
    return [x for x in COMPACT_LAYERS if x in options]


def quote_html(code, name, price, *, change='', color='', source=''):
    try:
        n = float(price)
        value = f'{n:,.2f}'.translate(str.maketrans(',.', '.,')) if isfinite(n) and n > 0 else '—'
    except (ValueError, TypeError, OverflowError):
        value = '—'
    tone = color if re.fullmatch(r'#[0-9a-fA-F]{6}', str(color)) else 'inherit'
    delta = f'<span style="font-size:14px;color:{tone}">{escape(str(change))}</span>' if change and value != '—' else ''
    return ('<div style="line-height:1.25;min-width:0;overflow-wrap:anywhere">'
            '<div style="display:flex;flex-wrap:wrap;align-items:baseline;column-gap:18px;row-gap:3px">'
            f'<span class="min3321a2-quote" style="display:inline-flex;align-items:baseline;gap:6px;flex-wrap:wrap;max-width:100%;min-width:0"><b style="font-size:32px">{escape(str(code))} <span style="font-size:24px;color:{tone}">{value}</span></b>{delta}</span>'
            f'<b style="font-size:20px;flex:1;min-width: min(140px,100%);text-align:center;overflow-wrap:anywhere">{escape(str(name))}</b></div>'
            f'<div style="font-size:11px;opacity:.78">{escape(str(source))}</div></div>')


def add_indicator(st, key, options, defaults):
    """Optional searchable picker; the existing layer widgets remain authoritative."""
    search_key = 'min3193_find_' + key
    def add():
        choice = st.session_state.get(search_key)
        if choice in options:
            current = st.session_state.get(key, defaults) or []
            st.session_state[key] = [x for x in options if x in current or x == choice]
        st.session_state[search_key] = None
    st.selectbox('Tìm & thêm chỉ báo', options, index=None, placeholder='Tìm RSI, MACD, Ichimoku…', key=search_key, on_change=add)
