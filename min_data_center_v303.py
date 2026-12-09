"""Exact indicator assembly without retaining every symbol's DataFrame."""
import logging
import time
LOG = logging.getLogger('min.data_center')
class LayoutMismatch(Exception):
    pass

def _assemble(raw, engine, slim, daily_keep, weekly_keep):
    import numpy as np
    import pandas as pd
    keep = {'D': daily_keep, 'W': weekly_keep, 'M': 0}
    totals = dict.fromkeys(keep, 0)
    groups = raw.groupby('Mã')
    for _, g in groups:
        counts = {'D':len(g), 'W':g['Ngày'].dt.to_period('W-FRI').nunique(), 'M':g['Ngày'].dt.to_period('M').nunique()}
        for tf, n in counts.items():
            totals[tf] += min(n, keep[tf]) if keep[tf] else n
    if not all(totals.values()): raise LayoutMismatch('empty frame')
    arrays, offsets = {}, dict.fromkeys(keep, 0)
    for _, g in groups:
        base = g[['Mã','Ngày'] + engine.NUMERIC_COLS]
        for tf in keep:
            f = engine.add_indicators(engine.resample_ohlcv(base, tf))
            f = slim(f.tail(keep[tf]).copy() if keep[tf] else f)
            if tf not in arrays:
                if any(not isinstance(dtype,np.dtype) for dtype in f.dtypes): raise LayoutMismatch('extension dtype')
                arrays[tf] = {c: np.empty(totals[tf],dtype=f[c].dtype) for c in f}
            dest=arrays[tf]
            if list(dest)!=list(f) or any(dest[c].dtype!=f[c].dtype for c in f): raise LayoutMismatch('mixed column layout/dtype')
            start=offsets[tf]; end=start+len(f)
            if end>totals[tf]: raise LayoutMismatch('row count overflow')
            for c in f: dest[c][start:end]=f[c].to_numpy(copy=False)
            offsets[tf]=end
            del f
    if offsets!=totals: raise LayoutMismatch('incomplete frame')
    frames={tf:pd.DataFrame(a,copy=False) for tf,a in arrays.items()}
    d=frames['D']
    if not d.empty and 'Chg_%' in d:
        d['Chg_%']=engine.mask_chg_gaps(d[['Mã','Ngày','Chg_%']])['Chg_%']
    for f in frames.values(): slim(f)
    return frames

def build_frames(raw,engine,slim,daily_keep,weekly_keep):
    from min_memory_ui2811 import build_frames_low_memory,memory_event
    started=time.monotonic(); memory_event('V303_DWM_START')
    try: result=_assemble(raw,engine,slim,daily_keep,weekly_keep)
    except LayoutMismatch as exc:
        LOG.warning('V303 exact assembler fallback: %s',exc); result=None
    if result is None: result=build_frames_low_memory(raw,engine,slim,daily_keep,weekly_keep)
    memory_event('V303_DWM_DONE',started)
    return result

def prepare_bundle(raw, engine, frames_fn, wy_fn):
    """One owner for raw/frames/Wyckoff/screener; no Streamlit serialized duplicates."""
    frames=frames_fn(raw)
    wy=wy_fn(frames['D'],'')
    market=engine.market_series(raw)
    screener=engine.build_screener(frames,market[0])
    if raw.empty or screener.empty: raise ValueError('Empty EOD bundle')
    return dict(raw=raw,frames=frames,wy=wy,market=market,screener=screener)

def wyckoff_table(df, key=''):
    import wyckoff as WYK
    out={}
    for code,g in df.groupby('Mã'):
        try: w=WYK.analyze(g.reset_index(drop=True))
        except Exception: w=None
        out[code]=WYK.compact(w)
    return out
