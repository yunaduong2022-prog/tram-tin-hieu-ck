"""Listing evidence separate from quote evidence. No inferred exchange from price.
Dated listing events are hints, not current listing-status or reference-price proof.
Catalog snapshots are stamped with actual observation date, never backdated.
"""
import csv, json, re
from datetime import date, timedelta
from pathlib import Path

BOARDS={'HOSE','HNX','UPCOM'}
CATALOG_DIRS={'SSI_STOCK_INFO_OBSERVED':'security_catalog_daily','SSI_FASTCONNECT_SECURITIES_OBSERVED':'security_catalog_fastconnect_daily'}
SOURCES=set(CATALOG_DIRS)

def _date(value):
    try:return date.fromisoformat(str(value))
    except (ValueError,TypeError):return None

def _symbol(value):
    s=str(value or '').strip().upper()
    return s if re.fullmatch(r'[A-Z][A-Z0-9]{2}',s) else ''

def _event_rows(root, target):
    try:
        with (root/'security_listing_events.csv').open(encoding='utf-8-sig',newline='') as f:
            for x in csv.DictReader(f):
                s=_symbol(x.get('symbol'));ex=x.get('exchange');kind=x.get('security_type')
                start=_date(x.get('effective_from'));end=_date(x.get('effective_to'));review=_date(x.get('reviewed_through'))
                if not s or ex not in BOARDS or kind!='stock' or not start or not review or review<start or (x.get('effective_to') and (not end or end<start)):continue
                if not start<=target<=min(end or date.max,review+timedelta(days=30)):continue
                if not all(str(x.get(k,'')).startswith('https://') for k in ('source_url','confirmation_url')):continue
                yield s,dict(symbol=s,exchange=ex,security_type=kind,evidence_date=start.isoformat(),effective_from=start.isoformat(),listing_status='unknown',source='DATED_LISTING_EVENT_HINT',source_url=x['source_url'])
    except (OSError,ValueError,TypeError):return

def _catalog_rows(root,target):
    paths=[(p,source) for source,directory in CATALOG_DIRS.items() for p in (root/directory).glob('*.json')]
    for p,source in sorted(paths,key=lambda item:(item[0].stem,item[1])):
        day=_date(p.stem)
        if not day or not 0<=(target-day).days<=14:continue
        try:
            payload=json.loads(p.read_text(encoding='utf-8-sig'))
            if payload['schema']!=1 or payload['observed_date']!=p.stem or payload['source']!=source or not isinstance(payload['rows'],list):continue
            seen=set(); rows=[]
            for r in payload['rows']:
                s=_symbol(r['symbol']);ex=r['exchange'];kind=r['security_type']
                if not s or s in seen or ex not in BOARDS or kind not in ('stock','other','unknown'):raise ValueError('invalid catalog')
                seen.add(s); rows.append((s,dict(symbol=s,exchange=ex,security_type=kind,evidence_date=p.stem,listing_status='unknown',source=payload['source'])))
            yield from rows
        except (OSError,ValueError,TypeError,KeyError):continue

def public_hose_observations(root, target):
    """Partial, dated SSI public stock catalog; never proof of trading.
    Enable for the post-transfer universe only, without rewriting history.
    """
    from listing_transfer_20261228 import CUTOVER
    if target.isoformat()<CUTOVER:return
    from hose_public_v3310 import load_catalog
    for p in sorted((root/'hose_public_v3310'/'catalog').glob('*.json')):
        day=_date(p.stem)
        if not day or not 0<=(target-day).days<=14:continue
        doc=load_catalog(root.parent,p.stem)
        if doc is None:continue
        for code in doc['stocks']:
            yield code,dict(symbol=code,exchange='HOSE',security_type='stock',evidence_date=p.stem,listing_status='unknown',source='SSI_IBOARD_PUBLIC_CATALOG_HINT')


def observations(data_dir,day):
    target=_date(day)
    if not target:return []
    root=Path(data_dir)
    from listing_transfer_20261228 import observations as transfer_observations
    return list(_event_rows(root,target))+list(_catalog_rows(root,target))+list(public_hose_observations(root,target))+list(transfer_observations(target))

def save_catalog(data_dir, observed_date, info,source='SSI_STOCK_INFO_OBSERVED'):
    """Persist a partial observation, not a universe. Preserve older observations;
    don't delete a same-day entry when a response is incomplete or conflicting."""
    target=_date(observed_date)
    if not target or not info:return 0
    if source not in SOURCES:raise ValueError('invalid catalog source')
    root=Path(data_dir)/CATALOG_DIRS[source];root.mkdir(parents=True,exist_ok=True)
    p=root/f'{target.isoformat()}.json'; merged={}
    if p.exists():
        old=json.loads(p.read_text(encoding='utf-8'))
        if old.get('schema')!=1 or old.get('observed_date')!=observed_date or old.get('source')!=source:raise ValueError('invalid existing catalog')
        for r in old['rows']:merged[r['symbol']]=(r['exchange'],r['security_type'])
    for s,(ex,kind) in info.items():
        if not _symbol(s) or ex not in BOARDS or kind not in ('stock','other','unknown'):continue
        if s in merged:
            prev=merged[s]
            if prev[0]!=ex or (prev[1]!='unknown' and kind!='unknown' and prev[1]!=kind):raise ValueError('conflicting same-day catalog')
            if kind=='unknown':kind=prev[1]
        merged[s]=(ex,kind)
    if not merged:return 0
    payload=dict(schema=1,observed_date=observed_date,source=source,rows=[dict(symbol=s,exchange=ex,security_type=k) for s,(ex,k) in sorted(merged.items())])
    tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');tmp.replace(p)
    return len(merged)
