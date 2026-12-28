"""Private, current-cohort sector preview; never writes or publishes source data.
Reuse existing sector engines; proposed children never enter any calculation.
"""
from pathlib import Path
import datetime as dt
import json
import os
import pandas as pd
import sector_master_v33181b2 as M
import sector_universe_v33181 as U
from sector_subindustry_v33181b27 import review
import min_sector_leaders_v3163 as L
import min_sector_v3160 as C

ROOT = Path(__file__).resolve().parent
PERIODS = {'Phiên':1, 'Tuần':5, 'Tháng':20, 'Quý':60}
ENV = 'MIN_SECTOR_B28_PRIVATE_SNAPSHOT'


def load_private(path, address, root=ROOT):
    if address not in ('127.0.0.1', '::1', 'localhost'):
        raise ValueError('Preview requires loopback server address')
    p = Path(path).expanduser().resolve(strict=True)
    if p.is_relative_to(Path(root).resolve()) or p.suffix.lower() != '.json':
        raise ValueError('Use a private JSON snapshot outside repository')
    doc = M.validate(json.loads(p.read_text(encoding='utf-8')))
    if doc.get('mapping_revision') != 'V33181B25':
        raise ValueError('B25 mapping revision required')
    if dt.date.fromisoformat(doc['observed_date']) > dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).date():
        raise ValueError('Future observation')
    return doc


def configured(st, asof=None):
    """Opt-in by local operator only; no URL, session or upload can enable it."""
    path = os.environ.get(ENV)
    if not path:
        return None
    try:
        address = st.get_option('server.address')
        if asof is not None:
            from sector_sync_v33181b32 import refresh
            doc, note = refresh(path, address, asof, ROOT, loader=load_private)
            if note: st.caption(note)
            return doc
        return load_private(path, address)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        st.warning('B28 xem trước: snapshot nội bộ không hợp lệ hoặc máy chủ không ở localhost. Giữ giao diện cũ.')
        return None


def catalog(doc, board='HOSE'):
    if board not in M.BOARDS: raise ValueError('Invalid board')
    day = dt.date.fromisoformat(doc['observed_date'])
    rows = [review(r, day) for r in doc['rows'] if r['exchange'] == board]
    by = {r['symbol']:r for r in rows}
    if len(by)!=len(rows): raise ValueError('Duplicate catalog symbol')
    parents={}; children={}
    for r in rows:
        if r['state'].startswith('EXCLUDED_'): continue
        parents.setdefault(r['parent'], []).append(r['symbol'])
        if r['state']=='EXISTING_CANONICAL':
            children.setdefault(r['parent'],{}).setdefault(r['canonical_child'],[]).append(r['symbol'])
    return {'rows':by,'parents':{k:sorted(v) for k,v in sorted(parents.items())}, 'children':children}


def select_members(cat, parent, child=None):
    if child is None: return cat['parents'].get(parent,[])
    return cat['children'].get(parent,{}).get(child,[])


def calculate(doc, raw, asof, benchmark, period, board='HOSE'):
    if period not in PERIODS.values(): raise ValueError('Unsupported period')
    cat=catalog(doc,board); end=pd.Timestamp(asof).normalize()
    if pd.isna(end): raise ValueError('Missing EOD date')
    # Only use official index dates as the common session calendar; no carry forward.
    b=pd.Series(benchmark,dtype=float).copy(); b.index=pd.to_datetime(b.index,errors='coerce').normalize()
    b=b[~b.index.isna() & ~b.index.duplicated(keep=False)].sort_index()
    b=b.loc[b.index<=end]; b=b.where(b.gt(0)&b.lt(float('inf'))).dropna()
    empty={'catalog':cat,'sectors':pd.DataFrame(),'stocks':pd.DataFrame(),'period':period,'asof':end,'reason':'','scores':pd.DataFrame(),'technical':pd.DataFrame()}
    if len(b)<=period or b.index[-1]!=end:
        return {**empty,'reason':'Thiếu VN-Index đúng ngày hoặc chưa đủ phiên.'}
    if end.date()>dt.date.fromisoformat(doc['observed_date']):
        return {**empty,'reason':'Danh mục cũ hơn ngày EOD; cần snapshot mới để xếp hạng.'}
    x=raw[['Mã','Ngày','Giá đóng cửa','Khối lượng khớp lệnh']].copy()
    x['Ngày']=pd.to_datetime(x['Ngày'],dayfirst=True,errors='coerce').dt.normalize()
    x['Mã']=x['Mã'].astype(str).str.upper().str.strip()
    dates=b.index[-121:]; x=x[x['Ngày'].isin(dates)&x['Mã'].isin(cat['rows'])]
    if x.empty: return {**empty,'reason':'Không có dữ liệu EOD cho danh mục.'}
    p,v=L.price_panels(x,end); p=p.reindex(dates); v=v.reindex_like(p)
    sectors,stocks,_=L.period_leaders(p,v,b,cat['parents'],period)
    # Existing absolute strength methodology, with official session grid preserved by a
    # benchmark marker row per session. Marker is never a group member.
    marker=pd.DataFrame({'Mã':'VNINDEX','Ngày':dates,'Giá đóng cửa':b.reindex(dates).values,'Khối lượng khớp lệnh':float('nan')})
    scores,technical,_=C.analytics(pd.concat([x,marker],ignore_index=True),b,cat['parents'],end)
    if not sectors.empty and not scores.empty:
        sectors=sectors.merge(scores[['Ngành','Điểm ngành','Chất lượng điểm']],on='Ngành',how='left',validate='one_to_one')
    return {**empty,'sectors':sectors,'stocks':stocks,'scores':scores,'technical':technical}


def member_table(result, parent, child=None):
    codes=select_members(result['catalog'],parent,child)
    rows=result['catalog']['rows']; s=result['stocks']
    out=pd.DataFrame([{'Mã':c,'Ngành chính':parent,'Ngành con':rows[c]['canonical_child']} for c in codes],columns=['Mã','Ngành chính','Ngành con']).set_index('Mã')
    metrics=['% kỳ','RS kỳ','GTGD TB (tỷ)','GTGD tăng (%)']
    out=out.join(s.reindex(columns=metrics),how='left')
    return out.sort_values('% kỳ',ascending=False,na_position='last',kind='stable').reset_index()


def research_rows(cat,parent=None):
    return [r for r in cat['rows'].values() if (parent is None or r['parent']==parent) and r['state']!='EXISTING_CANONICAL' and r['proposed_child']]
