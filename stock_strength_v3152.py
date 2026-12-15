"""Relative trading strength, independent of FA/TA and signal engines."""
import math

WEIGHTS = {'rs20': 0.30, 'r21': 0.25, 'r5': 0.20, 'r63': 0.15, 'x20': 0.10}
INDEX_CODES = ('VNINDEX', 'VN-INDEX', 'VNI', 'VN INDEX', '^VNINDEX')
PRICE = 'Giá đóng cửa'
VOL = 'Khối lượng khớp lệnh'
HIGH = 'Giá cao nhất'
LOW = 'Giá thấp nhất'
MODE_METRIC = {'Biến động giá': 'strength', 'Phạm vi giá': 'toHi', 'Thanh khoản': 'x20'}


def number(value):
    try:
        value = float(value)
        return value if math.isfinite(value) else None
    except (ValueError, TypeError, OverflowError):
        return None


def positive(value):
    v = number(value)
    return v is not None and v > 0


def percentile(values):
    """Average rank for ties, endpoints 0/100, singleton 50."""
    ordered = sorted(values, key=values.get)
    n = len(ordered)
    result = {}
    i = 0
    while i < n:
        j = i + 1
        while j < n and values[ordered[j]] == values[ordered[i]]:
            j += 1
        score = 50.0 if n == 1 else 100 * (i + j - 1) / (2 * (n - 1))
        result.update((c, score) for c in ordered[i:j])
        i = j
    return result


def score_rows(metrics):
    """Only complete cases participate in all five percentile distributions."""
    eligible = {c: {k: number(row.get(k)) for k in WEIGHTS} for c, row in metrics.items()}
    eligible = {c: row for c, row in eligible.items() if all(v is not None for v in row.values())}
    ranks = {k: percentile({c: row[k] for c, row in eligible.items()}) for k in WEIGHTS}
    return {c: round(sum(w * ranks[k][c] for k, w in WEIGHTS.items()), 1) for c in eligible}


def metrics_for_bars(bars, benchmark, asof):
    """bars=(date, close, high, low, volume); benchmark=(date, close).
    All windows end on the shared latest EOD; no filling missing dates/prices.
    """
    result = {}
    if not bars or bars[-1][0] != asof or len({b[0] for b in bars}) != len(bars):
        return result
    c = number(bars[-1][1])
    if not positive(c):
        return result
    if len(bars) >= 20:
        vols = [number(b[4]) for b in bars[-20:]]
        if all(v is not None and v >= 0 for v in vols) and sum(vols) > 0:
            result['x20'] = vols[-1] / (sum(vols) / 20)
    if len(bars) >= 250:
        window = bars[-250:]
        if all(positive(b[1]) and positive(b[2]) and positive(b[3]) and b[2] >= b[3] and b[3] <= b[1] <= b[2] for b in window):
            hi = max(b[2] for b in window)
            result['toHi'] = (hi / c - 1) * 100
    if len(bars) < 64 or len(benchmark) < 64:
        return result
    recent, bench = bars[-64:], benchmark[-64:]
    if [b[0] for b in recent] != [b[0] for b in bench] or len({b[0] for b in bench}) != 64:
        return result
    if not all(positive(b[1]) for b in recent) or not all(positive(b[1]) for b in bench):
        return result
    for n in (5, 21, 63):
        result[f'r{n}'] = (c / recent[-1-n][1] - 1) * 100
    result['rs20'] = (c / recent[-21][1]) / (bench[-1][1] / bench[-21][1])
    return result


def build_metrics(df, universe, index_path="data/index_prices.csv"):
    """Loaded EOD + existing index file for missing benchmark dates, never a proxy."""
    import pandas as pd
    codes = set(universe) - set(INDEX_CODES)
    if not codes or df.empty or not {'Mã', 'Ngày', PRICE, HIGH, LOW, VOL}.issubset(df.columns):
        return {}, False
    stock = df.loc[df['Mã'].isin(codes), 'Ngày']
    if stock.empty:
        return {}, False
    asof = stock.max()
    # Index only, choose one canonical series; never stitch multiple aliases.
    index_code = next((c for c in INDEX_CODES if (df['Mã'] == c).any()), None)
    benchmark = []
    idx = df.loc[(df['Mã'] == index_code) & (df['Ngày'] <= asof), ['Ngày', PRICE]].copy()
    # Separate index history is part of the repository. Fill only absent dates,
    # never override the active EOD values or mix distinct index types.
    if index_path is not None:
        try:
            extra = pd.read_csv(index_path, usecols=['Mã', 'Ngày', PRICE], encoding='utf-8-sig')
            extra['Ngày'] = pd.to_datetime(extra['Ngày'], dayfirst=True, errors='coerce')
            extra_code = next((c for c in INDEX_CODES if (extra['Mã'] == c).any()), None)
            extra = extra.loc[(extra['Mã'] == extra_code) & (extra['Ngày'] <= asof), ['Ngày', PRICE]]
            extra = extra.loc[~extra['Ngày'].isin(idx['Ngày']) & ~extra['Ngày'].duplicated(keep=False)]
            idx = pd.concat([idx, extra], ignore_index=True)
        except (OSError, ValueError, KeyError, TypeError):
            pass
    benchmark = list(idx.sort_values('Ngày').tail(64).itertuples(index=False, name=None))
    benchmark_ok = (len(benchmark) == 64 and benchmark[-1][0] == asof
                    and len({b[0] for b in benchmark}) == 64 and all(positive(b[1]) for b in benchmark))
    bars = df.loc[df['Mã'].isin(codes) & (df['Ngày'] <= asof), ['Mã', 'Ngày', PRICE, HIGH, LOW, VOL]]
    metrics = {}
    for code, group in bars.groupby('Mã', sort=False):
        data = group.sort_values('Ngày').tail(250).iloc[:, 1:]
        metrics[code] = metrics_for_bars(list(data.itertuples(index=False, name=None)), benchmark if benchmark_ok else [], asof)
    for code, score in score_rows(metrics).items():
        metrics[code]['strength'] = score
    return metrics, benchmark_ok


def rank_codes(codes, metrics, metric):
    """Rank inside the selected scope; scores were calculated outside it.
    Missing last, competition rank for ties, ticker tie-break only for display.
    """
    values = {c: number(metrics.get(c, {}).get(metric)) for c in codes}
    direction = 1 if metric == 'toHi' else -1
    order = sorted(values, key=lambda c: (values[c] is None, direction * values[c] if values[c] is not None else 0, c))
    ranks = {}
    prev = None
    rank = None
    for i, code in enumerate(order, 1):
        val = values[code]
        if val is None:
            ranks[code] = None
        else:
            if val != prev:
                rank = i
            ranks[code] = rank
        prev = val
    return order, ranks
