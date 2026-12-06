"""EOD price breakouts against previous trading-session highs/lows; no network."""
PERIODS = {"1 tuần": 5, "2 tuần": 10, "1 tháng": 21, "3 tháng": 63, "6 tháng": 126, "1 năm": 252, "2 năm": 504, "3 năm": 756}
OFF = "Không lọc"
OPTIONS = [OFF, *PERIODS]
FIELDS = ("fp_break_high", "fp_break_low")
COLS = ["Mã", "Ngày", "Giá cao nhất", "Giá thấp nhất", "Giá đóng cửa"]
LEVEL_COLS = {"high": "Đỉnh kỳ trước", "low": "Đáy kỳ trước"}

def active(p):
    return p.get('break_high', OFF) != OFF or p.get('break_low', OFF) != OFF

def labels(p):
    parts = []
    for k, text in [('break_high','Giá tăng vượt đỉnh'), ('break_low','Giá giảm thủng đáy')]:
        period = p.get(k, OFF)
        if period in PERIODS: parts.append(f'{text}: {period}')
    return ' hoặc '.join(parts)

def signature(raw):
    import hashlib
    import pandas as pd
    return hashlib.sha256(pd.util.hash_pandas_object(raw[COLS], index=False).values.tobytes()).hexdigest()

def evaluate(raw, latest, high=OFF, low=OFF):
    """Return matching and insufficient codes per enabled rule. Strict >/<, same EOD date,
    prior N distinct market sessions with valid high/low/close, no current bar in reference.
    Calendar is observed in the supplied daily dataset, not an official exchange calendar.
    """
    import pandas as pd
    import numpy as np
    rules = {k: PERIODS[v] for k,v in [('high', high),('low', low)] if v != OFF}
    result = {k: {'matched': set(), 'valid': set(), 'level': {}} for k in rules}
    if not rules: return result
    d = raw[COLS].copy()
    d['Ngày'] = pd.to_datetime(d['Ngày'], errors='coerce', dayfirst=True, format='mixed').dt.normalize()
    latest = pd.Timestamp(latest).normalize()
    d = d[d['Ngày'].notna() & (d['Ngày'] <= latest)]
    dates = pd.DatetimeIndex(d['Ngày'].unique()).sort_values()
    if len(dates)==0 or dates[-1] != latest: return result
    # Check only the necessary tail of full raw, not the truncated chart frames.
    d = d[d['Ngày'] >= dates[-min(len(dates), max(rules.values())+1)]]
    for c in COLS[2:]: d[c] = pd.to_numeric(d[c], errors='coerce')
    for code, g in d.groupby('Mã', sort=False):
        g = g.sort_values('Ngày')
        if g['Ngày'].duplicated().any() or g['Ngày'].iloc[-1] != latest: continue
        close = float(g['Giá đóng cửa'].iloc[-1])
        if not np.isfinite(close) or close <= 0: continue
        for k,n in rules.items():
            if len(dates)<n+1 or len(g)<n+1: continue
            tail = g.iloc[-(n+1):]
            if not pd.DatetimeIndex(tail['Ngày']).equals(dates[-(n+1):]): continue
            values = tail[COLS[2:]].to_numpy(dtype=float)
            h,l,c = values.T
            if not (np.isfinite(values).all() and (values>0).all() and (h>=c).all() and (l<=c).all()): continue
            result[k]['valid'].add(code)
            level = float(h[:-1].max() if k=='high' else l[:-1].min())
            result[k]['level'][code] = level
            if (k=='high' and close > level) or (k=='low' and close < level):
                result[k]['matched'].add(code)
    return result

def apply(data, result):
    if not result: return data
    matched = set().union(*(r['matched'] for r in result.values()))
    out = data.loc[data['Mã'].isin(matched)].copy()
    for side, rule in result.items():
        out[LEVEL_COLS[side]] = out['Mã'].map(rule.get('level', {}))
    return out

def notes(data, result, p):
    codes = set(data['Mã'])
    return [f"{label} ({p[key]}): {len(codes-r['valid'])}/{len(codes)} mã thiếu phiên hoặc giá hợp lệ; không đạt điều kiện này."
            for side,label,key in [('high','Vượt đỉnh','break_high'),('low','Thủng đáy','break_low')]
            if (r:=result.get(side)) is not None and codes-r['valid']]
