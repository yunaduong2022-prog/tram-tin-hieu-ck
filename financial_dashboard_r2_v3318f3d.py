"""Opt-in read-only PHR pilot. Pin immutable release; never publish or discover latest."""
import hashlib, json, re, tempfile, threading, time
from pathlib import Path
from datetime import datetime, timezone, timedelta, date
from decimal import Decimal
from copy import deepcopy
from contextlib import closing
import financial_easy_read_v3318 as F
import financial_r2_v3318f3c as R
import financial_warehouse_v3318f3 as W

LOCK=threading.RLock()
_CACHE=None  # One verified PHR series per process; no full database retained.
_FAILURE=None
RETRY_SECONDS=120
KEYS=('account_id','bucket','access_key_id','secret_access_key')

def today_vn(): return datetime.now(timezone(timedelta(hours=7))).date()

def settings(raw):
    if raw is None: return None
    dash=raw.get('financial_dashboard',{})
    if dash.get('enabled') is not True: return None
    if dash.get('display_rights_confirmed') is not True or dash.get('private_bucket_confirmed') is not True:
        raise ValueError('Approval required')
    release=R.hexid(dash.get('release'))
    market=raw.get('market_sync',{})
    sec=market if dash.get('use_market_config') is True else raw.get('financial_sync',{})
    if any(not isinstance(sec.get(k),str) or not sec[k].strip() for k in KEYS): raise ValueError('Missing credentials')
    c={k:sec[k].strip() for k in KEYS}
    if not re.fullmatch('[a-fA-F0-9]{32}',c['account_id']) or not re.fullmatch('[a-z0-9][a-z0-9.-]{1,62}',c['bucket']): raise ValueError('Invalid R2 config')
    if market.get('bucket')==c['bucket']:
        p=str(market.get('prefix','min-stock-data')).strip('/')
        if not p or p==R.PREFIX or p.startswith(R.PREFIX+'/') or R.PREFIX.startswith(p+'/'): raise ValueError('Namespace collision')
    return c,release

def read_verified(s3,bucket,release,baseline,asof):
    # R.fetch verifies manifest, SHA-256, size, schema, integrity, stats and all 275 baseline observations/dates.
    # A temporary file is removed after SQLite is closed; only the verified PHR pilot window survives.
    with tempfile.TemporaryDirectory(prefix='min-fin-') as td:
        db=Path(td)/'warehouse.sqlite'
        result=R.fetch(s3,bucket,release,db,baseline)
        values,dates=W.series(db,'PHR',asof)
        base=json.loads(Path(baseline).read_text(encoding='utf-8'))
        data={k:{} for k in F.METRICS};meta=deepcopy(base)
        for k,periods in base['values'].items():
            for p,expected in periods.items():
                q=F.quarter(p)
                if q is None or p not in values[k] or Decimal(values[k][p])!=Decimal(expected) or dates[k][p]!=base['public_dates'][k][p]:
                    raise ValueError('PHR approved window mismatch or unavailable as of today')
                data[k][q]=Decimal(values[k][p])/Decimal(1_000_000_000)
        if sum(map(len,data.values()))!=275: raise ValueError('Pilot coverage mismatch')
        meta.update(dashboard_source='R2',release=result['release'],verified_points=275)
        return data,meta

def load(st,baseline=None):
    """Existing static data is fallback; do not expose raw credentials/errors to UI."""
    global _CACHE,_FAILURE
    baseline=Path(baseline or F.CSV_EXTRACT)
    def fallback(status):
        data,meta=F.load_csv_series(baseline);return data,dict(meta,dashboard_source='CSV',r2_status=status)
    try:
        # Accessing Streamlit secrets can raise when no secrets file exists.
        raw=getattr(st,'secrets',None)
        if raw is None: return fallback('DISABLED')
        cfg=settings(raw)
        if cfg is None:return fallback('DISABLED')
    except Exception:
        return fallback('CONFIG_UNAVAILABLE')
    c,release=cfg;asof=today_vn()
    key=(hashlib.sha256(R.canonical(c)).hexdigest(),release,R.digest(baseline),asof.isoformat())
    with LOCK:
        if _CACHE is not None and _CACHE[0]==key:return deepcopy(_CACHE[1])
        if _FAILURE is not None and _FAILURE[0]==key and time.monotonic()-_FAILURE[1]<RETRY_SECONDS:return fallback('R2_UNAVAILABLE')
        try:
            s3=R.client(c)
            with closing(s3): result=read_verified(s3,c['bucket'],release,baseline,asof)
        except Exception:
            _FAILURE=(key,time.monotonic());return fallback('R2_UNAVAILABLE')
        _CACHE=(key,deepcopy(result));_FAILURE=None
        return result

def source_caption(meta):
    if meta.get('dashboard_source')=='R2':
        return 'Vietcap · R2 đã xác minh 275/275 điểm PHR · release '+meta['release'][:12]+' · chỉ kỳ đã đối chiếu, chưa tự động lấy BCTC mới.'
    state=meta.get('r2_status')
    status='R2 chưa bật' if state=='DISABLED' else 'R2 chưa khả dụng / chưa đủ cấu hình'
    return 'Vietcap · CSV dự phòng đã xác minh · '+status+' · dữ liệu tĩnh, chưa tự cập nhật.'
