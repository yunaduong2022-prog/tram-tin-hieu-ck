"""UI 2.8.11: memory-only transformations, using the existing engine."""
import logging
import os
import time

LOG = logging.getLogger('min.memory')


def rss_mb():
    try:
        import psutil
        return psutil.Process(os.getpid()).memory_info().rss / 1048576
    except Exception:
        return None


def memory_event(label, started=None):
    value = rss_mb()
    elapsed = '' if started is None else f' elapsed={time.monotonic()-started:.2f}s'
    # No market data, paths, credentials or session identifiers in logs.
    LOG.warning('MIN_UI2811 %s rss_mib=%s%s', label,
                'unknown' if value is None else f'{value:.1f}', elapsed)
    return value


def build_frames_low_memory(raw, engine, slim, daily_keep, weekly_keep):
    """Same order, full-history indicators and retention as the previous build.

    Release each timeframe's chunks as soon as concatenated. The engine's
    gap mask only needs three columns; never copy the complete daily frame.
    """
    import pandas as pd
    started = time.monotonic()
    memory_event('DWM_START')
    parts = {tf: [] for tf in ('D', 'W', 'M')}
    for _, g in raw.groupby('Mã'):
        base = g[['Mã', 'Ngày'] + engine.NUMERIC_COLS]
        for tf in parts:
            f = engine.add_indicators(engine.resample_ohlcv(base, tf))
            keep = daily_keep if tf == 'D' else weekly_keep if tf == 'W' else 0
            parts[tf].append(slim(f.tail(keep).copy() if keep else f))
        del base, f
    memory_event('DWM_PARTS', started)
    frames = {}
    for tf in ('D', 'W', 'M'):
        chunks = parts.pop(tf)
        frames[tf] = pd.concat(chunks, ignore_index=True)
        del chunks
    d = frames['D']
    # Preserve engine behavior (including the trading-calendar threshold).
    if not d.empty and 'Chg_%' in d:
        masked = engine.mask_chg_gaps(d[['Mã', 'Ngày', 'Chg_%']])
        d['Chg_%'] = masked['Chg_%']
        del masked
    for f in frames.values():
        slim(f)
    memory_event('DWM_DONE', started)
    return frames
