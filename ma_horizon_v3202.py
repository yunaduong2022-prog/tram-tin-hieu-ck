"""Read-only price/MA captions for the stock research horizon cards."""
from html import escape
from math import isfinite
import re

HORIZONS = (('Ngắn hạn', 'D'), ('Trung hạn', 'W'), ('Dài hạn', 'M'))


def positive(value):
    try:
        if isinstance(value, bool):
            return None
        v = float(value)
        return v if isfinite(v) and v > 0 else None
    except (ValueError, TypeError, OverflowError):
        return None


def fmt(value):
    return f'{value:.2f}'


def ma_note(price, tf, ma20, ma50):
    p = positive(price)
    if p is None:
        return 'Chưa đủ dữ liệu giá'
    pairs = []
    for n, value in ((20, ma20), (50, ma50)):
        v = positive(value)
        label = f'MA{n}({tf})'
        if v is None:
            pairs.append((None, label + ' chưa có dữ liệu'))
            continue
        relation = '=' if p == v else '≈' if fmt(p) == fmt(v) else '>' if p > v else '<'
        pairs.append((relation, label + ' ' + fmt(v)))
    (r1, a), (r2, b) = pairs
    if r1 is None and r2 is None:
        return f'Chưa đủ dữ liệu MA20/50({tf})'
    if r1 == r2:
        return f'P {r1} {a} và {b}'
    if r1 is None:
        return f'P {r2} {b}; {a}'
    if r2 is None:
        return f'P {r1} {a}; {b}'
    return f'P {r1} {a}, P {r2} {b}'


def collect_ma_notes(frames, code, price, *, fresh=True):
    """Match app._ma_row_html: full raw frames, including current W/M candle.
    Monthly MA requires consecutive months, as in the existing chart header.
    Never infer values from shorter analysis frames or a missing price.
    """
    if not fresh:
        return {name: 'Giá/MA chưa cập nhật' for name, _ in HORIZONS}
    import pandas as pd
    def latest(tf, n):
        col = 'MA' + str(n)
        try:
            f = frames[tf]
            if tf == 'M':
                rows = f.loc[f['Mã'] == code, ['Ngày', col]].sort_values('Ngày').tail(n)
                months = [d.year * 12 + d.month for d in pd.to_datetime(rows['Ngày'], errors='raise')]
                if len(months) != n or not all(b - a == 1 for a, b in zip(months, months[1:])):
                    return None
                return positive(pd.to_numeric(rows[col], errors='coerce').iloc[-1])
            return positive(pd.to_numeric(f.loc[f['Mã'] == code, col], errors='coerce').iloc[-1])
        except (KeyError, TypeError, ValueError, IndexError, AttributeError, ArithmeticError):
            return None
    return {name: ma_note(price, tf, latest(tf, 20), latest(tf, 50)) for name, tf in HORIZONS}


def note_html(note):
    if not note:
        return ''
    # Escape all data, including comparison operators, before inserting markup.
    parts = re.split(r'(P [<>=≈](?= MA(?:20|50)\([DWM]\)))', str(note))
    colors = {'<': 'var(--red,#d14343)', '>': 'var(--green,#08785e)'}
    for i in range(1, len(parts), 2):
        token = parts[i]
        color = colors.get(token[-1], 'inherit')
        parts[i] = f'<span style="color:{color};font-weight:700">{escape(token)}</span>'
    for i in range(0, len(parts), 2):
        parts[i] = escape(parts[i])
    return (' <span class="min3202-ma-note" style="font-size:12px;font-weight:500;'
            'color:var(--txt,inherit);overflow-wrap:anywhere;'
            'font-variant-numeric:tabular-nums;text-transform:none">(' + ''.join(parts) + ')</span>')
