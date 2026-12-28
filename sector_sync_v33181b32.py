"""Local-only snapshot refresh and read-only coverage diagnostics. No publication."""
import datetime as dt
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
from html import escape
import pandas as pd

_LOCK = threading.Lock()
ICT = dt.timezone(dt.timedelta(hours=7))


def refresh(path, address, asof, root, *, loader, runner=subprocess.run, cooldown=900):
    """An existing valid local opt-in is mandatory. Failed refresh retains old data,
    which the existing freshness gate will refuse to rank against newer EOD.
    """
    seed = Path(path).expanduser().resolve(strict=True)
    doc = loader(seed, address, root)
    end = pd.Timestamp(asof).date()
    if end > dt.datetime.now(ICT).date():
        return doc, 'Ngày EOD tương lai; không làm mới.'
    with _LOCK:
        cache = seed.parent / 'b32_refresh'
        if cache.resolve().is_relative_to(Path(root).resolve()):
            raise ValueError('Private refresh must remain outside repository')
        try:
            cache.mkdir(exist_ok=True)
        except OSError:
            return doc, 'Không ghi được kho snapshot nội bộ; giữ bản dự phòng.'
        # Reuse newest validated archive on reruns and after restarting Streamlit.
        for f in sorted(cache.glob('snapshot-*.json'), reverse=True):
            try:
                candidate = loader(f, address, root)
                if candidate['observed_at'] > doc['observed_at']:
                    doc = candidate
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                continue
        if dt.date.fromisoformat(doc['observed_date']) >= end:
            return doc, ''
        marker = cache / 'last_attempt'
        if marker.exists() and time.time() - marker.stat().st_mtime < cooldown:
            return doc, 'Nguồn chưa đồng bộ; giữ bản dự phòng, không xếp hạng với EOD mới. Thử lại sau 15 phút khi mở trang.'
        try:
            marker.touch()
            with tempfile.TemporaryDirectory(dir=cache) as tmp:
                snap = Path(tmp)/'snapshot.json'; report = Path(tmp)/'report.json'
                proc = runner([sys.executable,'-X','utf8',str(Path(root)/'sector_master_v33181b2.py'), '--root',str(Path(root)/'data'),'--report',str(report),'--private-snapshot',str(snap)],cwd=root,timeout=180,capture_output=True,check=False)
                if proc.returncode != 0:
                    raise ValueError('Probe failed')
                new = loader(snap,address,root)
                if dt.date.fromisoformat(new['observed_date']) < end or new['observed_at'] <= doc['observed_at']:
                    raise ValueError('Stale observation')
                stamp=dt.datetime.fromisoformat(new['observed_at']).strftime('%Y%m%d-%H%M%S')
                # Store outside repo; same filesystem atomic move, keep prior snapshots.
                report.replace(cache/f'report-{stamp}.json')
                snap.replace(cache/f'snapshot-{stamp}.json')
                return new, 'Đã tự làm mới danh mục nội bộ theo EOD.'
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
            return doc, 'Làm mới danh mục chưa thành công; giữ bản dự phòng, không xếp hạng với EOD mới.'


def board_changes(previous, current):
    a={r['symbol']:r['exchange'] for r in previous['rows']}; b={r['symbol']:r['exchange'] for r in current['rows']}
    return {c:(a[c],b[c]) for c in sorted(a.keys() & b.keys()) if a[c]!=b[c]}


def coverage_summary(doc, raw, asof, benchmark=None):
    """Same ticker history across venue changes, no inferred values or merges of providers."""
    import min_sector_leaders_v3163 as L
    codes=sorted(r['symbol'] for r in doc['rows'] if r['exchange']=='HOSE')
    x=raw[raw['Mã'].astype(str).str.upper().str.strip().isin(codes)]
    p,v=L.price_panels(x,asof)
    end=pd.Timestamp(asof).normalize()
    if benchmark is not None:
        b=pd.Series(benchmark,dtype=float); b.index=pd.to_datetime(b.index,errors='coerce').normalize()
        b=b[~b.index.isna()&~b.index.duplicated(keep=False)].sort_index()
        b=b[(b.index<=end)&b.gt(0)&b.lt(float('inf'))]
        p=p.reindex(index=b.index[-121:])
    p=p.reindex(columns=codes); v=v.reindex_like(p)
    return pd.DataFrame({'Mã':codes,'Số phiên có giá (121 gần nhất)':p.count().reindex(codes).values,
        'Có giá EOD':p.reindex(index=[end]).notna().iloc[0].values,
        'Có KL EOD':v.reindex(index=[end]).notna().iloc[0].values})


def previous_observation(doc, path, address, root, loader):
    """Look only in existing local snapshot folders, never walk the whole disk."""
    if not path:return None
    seed=Path(path).expanduser().resolve()
    candidates=[seed,*seed.parent.glob('b32_refresh/snapshot-*.json')]
    if seed.parent.name.startswith('MIN_B28_PRIVATE_'):
        candidates.extend(seed.parent.parent.glob('MIN_B28_PRIVATE_*/snapshot.json'))
    best=None
    for candidate in candidates:
        try:
            old=loader(candidate,address,root)
            if old['observed_date']<doc['observed_date'] and (best is None or old['observed_at']>best['observed_at']):best=old
        except (OSError,ValueError,KeyError,TypeError,AttributeError):continue
    return best


def short_name(value):
    if not isinstance(value,str):return value
    import re
    return re.sub(r'^(?:Công ty cổ phần|Công ty CP|CTCP|Ngân hàng TMCP)\s*','',value,flags=re.I).strip() or value


def filter_members(t,min_cap=0,min_liq=0):
    out=t.copy()
    for c,n in [('Vốn hóa TC (tỷ)',min_cap),('GTGD TB (tỷ)',min_liq)]:
        if n>0:
            v=pd.to_numeric(out[c],errors='coerce');out=out[v.ge(n)&v.lt(float('inf'))]
    return out


def heat_color(v):
    if pd.isna(v):return '#657080'
    if v==0:return '#80713b'
    a=min(abs(float(v))/10,1)
    low=(63,43,53) if v<0 else (27,59,49)
    high=(190,42,66) if v<0 else (25,151,106)
    return '#'+''.join(f'{round(x+(y-x)*a):02x}' for x,y in zip(low,high))


def metric_card(st,label,value,tone='neutral'):
    bg,fg={'neutral':('#263443','#dae5ef'),'green':('#193b32','#64d7af'),'red':('#39252f','#ef8290'),'blue':('#20374c','#85bdf2'),'amber':('#393225','#e4bd71')}[tone]
    st.markdown(f'<div style="border-radius:10px;border:1px solid {fg}44;padding:12px;background:linear-gradient(120deg,{bg},#222b38);color:{fg}"><div style="font-size:.85rem">{escape(str(label))}</div><div style="font-size:1.65rem;font-weight:650">{escape(str(value))}</div></div>',unsafe_allow_html=True)
