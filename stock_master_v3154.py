"""One research cap basis, explicit provenance; no provider calls or trading filters."""
from datetime import date, datetime
from math import isfinite, isclose
from collections import defaultdict

CAP_LABEL = 'Vốn hóa (tỷ)'
PRESETS = (0,500,1000,2000,5000,10000,50000)
SORTS = {'cap_high':'Vốn hóa cao nhất','cap_low':'Vốn hóa thấp nhất'}

def positive(x):
    try:
        v=float(x)
        return v if isfinite(v) and v>0 else None
    except (TypeError,ValueError,OverflowError):return None

def stamp(x):
    for fmt in ('%Y-%m-%d','%d/%m/%Y'):
        try:return datetime.strptime(str(x).strip(),fmt).date().isoformat()
        except (TypeError,ValueError):pass
    return None

def code(x):return str(x).strip().upper()

def eligible_rows(rows, field, day, datefield=None, manual=False):
    groups=defaultdict(list)
    for r in rows:
        c=code(r.get('Mã','')); d=stamp(r.get(datefield)) if datefield else None
        if not c or c in ('NAN','NONE') or (d and day and d>day):continue
        raw=r.get(field)
        if manual:raw=str(raw).strip().replace(' ','').replace(',','.')
        v=positive(raw)
        if v is not None:groups[c].append((d,v))
    out={}
    for c,entries in groups.items():
        # Latest dated observation, otherwise undated. Conflicting equal-priority values are not used.
        d=max((d for d,_ in entries if d),default=None)
        vals={v for t,v in entries if t==d}
        if len(vals)==1:out[c]=(next(iter(vals)),d)
    return out

def resolve_caps(prices, day, *, metadata=(), info=(), shares=(), ranking=(), manual=(), canonical=None):
    """thousand VND × shares / 1e6 = billion VND. Never round before filtering.
    Priority: explicit manual cap > matching canonical FA shares > ranking shares > info shares > shares file > metadata snapshot > ranking snapshot.
    Undated/old source quantities are reference estimates, not verified current outstanding shares.
    """
    day=stamp(day)
    sources=[(ranking,'Số CP lưu hành','Cập nhật nguồn','WiData / xep_hang_nganh.csv'),(info,'SLCP lưu hành (cp)',None,'thong_tin_chung.csv'),(shares,'Số CP lưu hành','Cập nhật','shares_outstanding.csv')]
    sh=[(label,eligible_rows(rows,field,day,df)) for rows,field,df,label in sources]
    md=eligible_rows(metadata,'Vốn hóa TT',day,'Cập nhật'); rk=eligible_rows(ranking,'Vốn hóa (tỷ)',day,'Cập nhật nguồn'); mn=eligible_rows(manual,'Vốn hóa TT',day,'Cập nhật',True)
    canonical=canonical or {}; prices={code(c):positive(v) for c,v in prices.items()}; out={}
    for c in set(prices)|set(md)|set(rk)|set(mn):
        px=prices.get(c); item={'cap':None,'source':None,'source_day':None,'price_day':None,'shares':None,'kind':'missing'}
        if c in mn:
            v,d=mn[c];item.update(cap=v,source='nhap_tay.csv',source_day=d,kind='snapshot')
        elif c=='PHR' and px is not None and day and day>='2026-11-02' and not any(c in m and m[c][1] and m[c][1]>'2026-12-17' for _,m in sh):
            # HOSE 2113/TB-SGDHCM 26/10/2026; VSDC verification 17/12/2026. Last known; defer to newer dated share observations.
            item.update(cap=px*243897799/1e6,source='HOSE 2113/TB-SGDHCM / VSDC (last confirmed 17/12/2026)',source_day='2026-11-02',price_day=day,shares=243897799,kind='estimate')
        elif px is not None and day:
            options=[]
            if c in canonical:options.append(canonical[c])
            options += [(m[c][0],m[c][1],label) for label,m in sh if c in m]
            for n,d,label in options:
                n=positive(n)
                if n is not None and n.is_integer() and n<100_000_000_000 and not(d and d>day):
                    item.update(cap=px*n/1e6,source=label,source_day=d,price_day=day,shares=int(n),kind='estimate');break
        if item['cap'] is None:
            for label,m in [('stock_metadata.csv',md),('WiData / xep_hang_nganh.csv',rk)]:
                if c in m:
                    v,d=m[c];item.update(cap=v,source=label,source_day=d,kind='snapshot');break
        out[c]=item
    return out

def canonical_shares(prices,day,bds=None,ck=None):
    """Only the exact matching valuation basis already eligible for the chart FA."""
    result={}
    for state,kind in ((bds,'bds'),(ck,'ck')):
        if not state or state.get('day')!=day:continue
        for c,e in state.get('results',{}).items():
            if e.get('score') is None:continue
            p=positive(prices.get(c))
            if not p:continue
            if kind=='bds':
                v=state.get('valuations',{}).get(c) or {}; q=v.get('basis',{}); vpx=positive(v.get('price')); n=positive(q.get('CP tham chiếu ZIP')); label='FA BĐS / CP tham chiếu ZIP'
            else:
                v=state.get('prices',{}).get(c); q=e.get('raw',{});vpx=positive(v[2]) if v and len(v)>2 else None;n=positive(q.get('CP lưu hành Q3 nguồn'));label='FA chứng khoán / CP tham chiếu Q3'
            if n and vpx and isclose(vpx,p*1000,rel_tol=1e-9):result.setdefault(c,(n,None,label))
    return result

def cap_values(records):return {c:v for c,r in records.items() if (v:=positive(r.get('cap'))) is not None}

def cap_range_valid(lo,hi):
    try:return isfinite(lo) and isfinite(hi) and 0<=lo and 0<=hi and (hi==0 or lo<=hi)
    except TypeError:return False

def filter_caps(codes,caps,lo=0,hi=0):
    if not cap_range_valid(lo,hi):return []
    if lo==hi==0:return list(codes)
    return [c for c in codes if (v:=positive(caps.get(c))) is not None and v>=lo and (hi==0 or v<=hi)]

def sort_metrics(metrics,caps,codes):
    out={c:dict(metrics.get(c,{})) for c in codes}
    for c,m in out.items():
        v=positive(caps.get(c))
        if v is not None:m.update(cap_high=v,cap_low=-v)
    return out

def master_rows(rows,cap_records,fund_map):
    """Merge by ticker without altering MIN/ICB group membership or listing evidence."""
    out=[]
    for r in rows:
        c=r['Mã']; item=cap_records.get(c,{})
        out.append(dict(r,**{CAP_LABEL:positive(item.get('cap')),'Nguồn vốn hóa':item.get('source'),'Ngày nguồn vốn hóa':item.get('source_day'),'Ngày giá vốn hóa':item.get('price_day'),'SLCP tham chiếu':item.get('shares'),'Loại vốn hóa':item.get('kind','missing'),'Tên doanh nghiệp':fund_map.get(c,{}).get('Tên công ty')}))
    return out
