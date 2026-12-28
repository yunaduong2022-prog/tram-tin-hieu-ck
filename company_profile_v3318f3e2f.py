"""Shared, offline HOSE profile evidence reader. Never updates trading/valuation data."""
from collections import Counter
from datetime import date, datetime
from pathlib import Path
from html import escape
from urllib.parse import urlsplit
import csv, json, re
import company_profile_v3318f3e2d as M
import company_profile_sources_v3318f3e2e as E

FOLDER='company_profile_v3318f3e2f'
SECTIONS=('identity','shareholders','ownership_groups','management','subsidiaries','registered_shares')
PILOTS=('PHR','HPG','FPT','IDC','MWG','VNM','BID','MBB','SJS')

def stamp(v,asof):
    for fmt in ('%Y-%m-%d','%d/%m/%Y'):
        try:
            d=datetime.strptime(str(v),fmt).date()
            return d.isoformat() if d<=asof else ''
        except (ValueError,TypeError):pass
    return ''

def read_csv(path):
    try:
        if not path.is_file() or path.stat().st_size>20_000_000:return []
        with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
    except (OSError,UnicodeError,csv.Error):return []

def choose(items, value=lambda x:x):
    if not items:return None
    rank=max((x['as_of'],x['published']) for x in items)
    best=[x for x in items if (x['as_of'],x['published'])==rank]
    # Conflicting same-priority facts are withheld, not resolved by file order.
    if len({json.dumps(value(x),sort_keys=True,ensure_ascii=False) for x in best})!=1:return None
    return sorted(best,key=lambda x:(x.get('source',''),x.get('url','')))[0]

def valid_section(k,s,asof):
    if not isinstance(s,dict) or s.get('verified') is not True:return False
    if not M.day(s.get('as_of'),asof) or not M.day(s.get('published'),asof) or s['published']<s['as_of']:return False
    if not M.text(s.get('source')) or not M.safe_url(s.get('url')):return False
    if k=='identity':
        f=s.get('fields');return isinstance(f,dict) and bool(f) and set(f)<=set(E.FIELDS) and all(valid_field(a,b,asof) for a,b in f.items())
    if k=='registered_shares':
        n=M.numeric(s.get('value'));return n is not None and n>0 and n.is_integer() and n<100_000_000_000 and urlsplit(s['url']).hostname=='vsdc.vn'
    if k=='ownership_groups':return bool(M.group_chart(s,asof))
    rows=s.get('rows')
    if not isinstance(rows,list) or not rows or len(rows)>2000 or any(not isinstance(r,dict) or not M.text(r.get('name')) for r in rows):return False
    if k=='shareholders':
        rs=M.shareholder_rows(s,asof)
        if len(rs)!=len(rows):return False
        for raw,r in zip(rows,rs):
            if raw.get('pct') is not None and r['pct'] is None:return False
            if raw.get('shares') is not None and (r['shares'] is None or not r['shares'].is_integer()):return False
        return not s.get('non_overlapping') or bool(M.ownership_chart(rs,s['as_of']))
    if k=='management':return all(M.text(r.get('role')) for r in rows)
    if k=='subsidiaries':return all(M.text(r.get('kind')) and (r.get('pct') is None or M.numeric(r['pct'],100) is not None) for r in rows)
    return False

def valid_field(k,v,asof):
    if k=='website':return bool(M.safe_url(v))
    if k=='listed':return bool(M.day(v,asof))
    if k=='founded':return bool(re.fullmatch(r'\d{4}',str(v)) and 1800<=int(v)<=asof.year)
    if k in ('charter_capital_bn','shares_outstanding','free_float_pct','foreign_room_pct'):
        n=M.numeric(v,100 if k.endswith('_pct') else None)
        return n is not None and (k!='shares_outstanding' or 0<n<100_000_000_000 and n.is_integer()) and (k!='charter_capital_bn' or n>0)
    return bool(M.text(v))

def load_records(root,code,asof):
    """One or many reviewed section snapshots per symbol; no network, no upload in UI."""
    if not re.fullmatch(r'[A-Z][A-Z0-9]{2}',code):return []
    root=Path(root)/FOLDER
    # A flat per-ticker file or directory of historical versions, both optional.
    paths=[root/(code+'.json')]+sorted((root/code).glob('*.json'))
    out=[]
    for p in paths:
        try:
            if not p.is_file() or p.is_symlink() or p.stat().st_size>1_000_000:continue
            raw=json.loads(p.read_text(encoding='utf-8-sig'))
            if not isinstance(raw,dict) or raw.get('symbol')!=code or raw.get('schema')!=1:continue
            # Public VSDC factual notices are a separate record class; all other new imports need review and display permission.
            public=raw.get('record_class')=='public_vsdc_notice'
            if not public and (raw.get('display_rights_confirmed') is not True or not M.text(raw.get('reviewed_by'))):continue
            for k in SECTIONS:
                if public and k!='registered_shares':continue
                s=raw.get(k)
                if valid_section(k,s,asof):out.append((k,s))
        except (OSError,ValueError,TypeError,UnicodeError):continue
    return out

def records(root,code,asof):
    # Retain existing D/E evidence. Do not mutate old files or merge ownership lists across dates.
    items=list(E.archive(root,code,asof).items())+list(M.load_snapshot(root,code,asof).items())
    # Recover older E identity fields when a newer D snapshot supplies only a subset.
    if re.fullmatch(r'[A-Z][A-Z0-9]{2}',code):
        p=Path(root)/'company_profile_v3318f3e2e'/(code+'.json')
        try:
            if p.is_file() and p.stat().st_size<=200000:
                raw=json.loads(p.read_text(encoding='utf-8-sig'))
                if isinstance(raw,dict) and raw.get('symbol')==code:
                    s=raw.get('identity')
                    if valid_section('identity',s,asof):items.append(('identity',s))
        except (OSError,ValueError,TypeError,UnicodeError):pass
    from company_profile_latest_v3318f3e2g import public_records
    return items+load_records(root,code,asof)+public_records(root,code,asof)

def archive(root,code,asof,items=None):
    items=records(root,code,asof) if items is None else items
    result={}
    for k in SECTIONS:
        xs=[s for a,s in items if a==k]
        def val(s):
            if k=='identity':return s.get('fields')
            if k=='registered_shares':return s.get('value')
            return (s.get('rows'),s.get('values'),s.get('non_overlapping'))
        chosen=choose(xs,val)
        if chosen:result[k]=chosen
    return result

def fields(root,code,asof,items=None):
    items=records(root,code,asof) if items is None else items
    # Preserve PHR official share evidence and undated website fallback from E.
    fallback=E.identity_fields(root,code,asof,{})
    result={}
    for k in E.FIELDS:
        xs=[]
        for kind,s in items:
            f=s.get('fields',{})
            if kind=='identity' and isinstance(f,dict) and k in f and valid_field(k,f[k],asof):xs.append(dict(s,value=f[k]))
        r=fallback.get(k)
        if r and r.get('date') and r['date']<=asof.isoformat():
            # Preserve its documented confirmation date for PHR, not the effective date as publication.
            pub='2026-12-17' if code=='PHR' and k=='shares_outstanding' else r['date']
            if pub<=asof.isoformat():xs.append(dict(r,as_of=r['date'],published=pub))
        s=choose(xs,lambda x:x['value'])
        if s:
            v=s['value']
            if k in ('charter_capital_bn','shares_outstanding','free_float_pct','foreign_room_pct'):v=M.numeric(v)
            result[k]=dict(value=v,date=s['as_of'],published=s['published'],source=s['source'],url=s['url'],retrieved=s.get('retrieved'))
        elif not xs and r:result[k]=r
    return result

def references(root,asof,cat):
    """Dated local rows are separate, never promoted to verified outstanding shares."""
    codes=set((cat or {}).get('stocks',{}));root=Path(root);out={};candidates={}
    for row in read_csv(root/'shares_outstanding.csv'):
        c=row.get('Mã');d=stamp(row.get('Cập nhật'),asof);n=M.numeric(row.get('Số CP lưu hành'))
        if c not in codes or not d or n is None or not 0<n<100_000_000_000 or not n.is_integer():continue
        candidates.setdefault(c,[]).append(dict(value=int(n),as_of=d,published=d,source='shares_outstanding.csv · ngày cập nhật, chưa đối chiếu'))
    for c,rs in candidates.items():
        r=choose(rs,lambda x:x['value'])
        if r:out[c]=r
    return out

def audit(root,asof):
    cat=E.catalog(root,asof);codes=sorted((cat or {}).get('stocks',{}));refs=references(root,asof,cat);counts=Counter();detail=[]
    for c in codes:
        b=E.basic(root,c,asof,cat);items=records(root,c,asof);s=archive(root,c,asof,items);f=fields(root,c,asof,items)
        flags={k:bool(b.get(k)) for k in ('name','exchange','sector')}
        flags.update({k:k in f and bool(f[k].get('date')) for k in E.FIELDS})
        flags.update({k:bool(s.get(k)) for k in SECTIONS if k!='identity'})
        flags['dated_local_shares_reference']=c in refs
        counts.update({k:int(v) for k,v in flags.items()});detail.append(dict(symbol=c,**flags))
    return dict(asof=asof.isoformat(),catalog_date=(cat or {}).get('date'),catalog_count=len(codes),coverage=dict(counts),pilots={r['symbol']:r for r in detail if r['symbol'] in PILOTS},rows=detail,note='Coverage of stored observations, not a certified listing universe or proof of current data.')

def render_identity(st,code,root,asof,snap,dark,items=None):
    from company_profile_latest_v3318f3e2g import freshness,history
    cat=E.catalog(root,asof);b=E.basic(root,code,asof,cat);f=fields(root,code,asof,items)
    def show(k,n=None):
        v=f.get(k,{}).get('value');return M.fmt(v,n) if n is not None else str(v) if v is not None else '—'
    st.markdown('**'+escape(code)+' · '+escape(str(f.get('legal_name',{}).get('value') or b['name']))+'**')
    st.caption((b['exchange']+' · '+b.get('exchange_source','')+' · '+b['exchange_date']+' (không xác nhận trạng thái giao dịch)' if b['exchange'] else 'Chưa có danh mục sàn đủ điều kiện')+' · '+(b['sector'] or 'Chưa phân nhóm')+' · '+b['sector_source'])
    bg='linear-gradient(115deg,#20383e,#243140)' if dark else 'linear-gradient(115deg,#e8f5f1,#eef2f8)';fg='#ecf4f8' if dark else '#17323d';muted='#b0c0ce' if dark else '#466372';border='#354856' if dark else '#cbdce4'
    parts=[]
    for k,label,n in [('charter_capital_bn','Vốn điều lệ (tỷ)',2),('shares_outstanding','CP lưu hành',0),('free_float_pct','Free-float (%)',2),('foreign_room_pct','Room NN còn lại (%)',2)]:
        r=f.get(k,{ });note=('Ngày số liệu '+r['date']) if r.get('date') else 'Chưa có nguồn phù hợp'
        if freshness(k,r.get('date'),asof)=='REVIEW_DUE':note+=' · Cần rà soát mới'
        parts.append(f'<div style="min-width:0;padding:12px 14px;background:{bg};border:1px solid {border};border-radius:10px;color:{fg}"><div style="font-size:12px;color:{muted}">{escape(label)}</div><div style="font-size:21px;font-weight:700;margin:5px 0;overflow-wrap:anywhere">{escape(show(k,n))}</div><div style="font-size:11px;color:{muted}">{escape(note)}</div></div>')
    st.html('<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(155px,1fr));gap:8px">'+''.join(parts)+'</div>')
    reg=snap.get('registered_shares');ref=references(root,asof,cat).get(code)
    if reg:
        st.caption('VSDC · CP đăng ký theo thông báo '+reg['as_of']+': '+M.fmt(reg['value'],0)+' · không thay thế CP lưu hành.')
        st.link_button('Thông báo VSDC',reg['url'])
        if f.get('shares_outstanding',{}).get('date','')<reg['as_of']:st.caption('Số CP lưu hành (nếu có) thuộc mốc cũ hơn thông báo đăng ký; cần đối chiếu lại trước khi sử dụng.')
    if ref:
        with st.expander('Số CP tham chiếu lưu trữ · chưa đối chiếu'):
            st.caption(M.fmt(ref['value'],0)+' · cập nhật '+ref['as_of']+' · '+ref['source']+'. Không dùng thay CP lưu hành.')
    with st.container(border=True):
        st.markdown('**Thông tin doanh nghiệp**')
        st.dataframe([{'Thông tin':label,'Giá trị':show(k),'Ngày số liệu':f.get(k,{}).get('date') or '—'} for k,label in [('founded','Năm thành lập'),('listed','Ngày niêm yết'),('headquarters','Trụ sở chính')]],hide_index=True,use_container_width=True)
        if f.get('website'):st.link_button('Website doanh nghiệp',f['website']['value'])
        with st.expander('Nguồn & ngày số liệu từng trường'):
            for k,r in f.items():
                st.caption(dict(legal_name='Tên pháp lý',founded='Năm thành lập',listed='Ngày niêm yết',headquarters='Trụ sở',website='Website',charter_capital_bn='Vốn điều lệ',shares_outstanding='CP lưu hành',free_float_pct='Free-float',foreign_room_pct='Room NN còn lại').get(k,k)+' · '+(r.get('date') or 'Không rõ ngày')+' · '+r.get('source','')+' · công bố '+(r.get('published') or '—'))
                if r.get('retrieved'):st.caption('Truy xuất '+r['retrieved'])
                if r.get('url'):st.link_button('Nguồn '+k,r['url'])
        with st.expander('Lịch sử công bố hồ sơ'):
            h=history(items if items is not None else records(root,code,asof))
            if h:st.dataframe([{'Trường':x['field'],'Giá trị / số dòng':str(x['value']),'Ngày số liệu':x['as_of'],'Công bố':x['published'],'Truy xuất':x['retrieved'] or '—','Nguồn':x['source']} for x in h],hide_index=True,use_container_width=True)
            else:st.caption('Chưa có lịch sử đã lưu.')
        st.caption('Hồ sơ lịch sử. Room còn lại khác tỷ lệ sở hữu nước ngoài; CP đăng ký khác CP lưu hành; không suy ra free-float.')
