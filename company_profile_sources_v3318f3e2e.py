"""Read-only profile evidence, no network calls or trading data writes."""
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import csv, json, re
import company_profile_v3318f3e2d as M

PILOTS=('PHR','HPG','FPT','MWG','VNM')
FIELDS=('legal_name','founded','listed','headquarters','website','charter_capital_bn','shares_outstanding','free_float_pct','foreign_room_pct')

def today():return datetime.now(timezone(timedelta(hours=7))).date()
def catalog(root,asof):
    from stock_research_hose_v3318f3e2 import catalog as existing
    return existing(Path(root).parent,asof)

def row(root,name,code,key):
    try:
        import research_data_v301 as R
        return R.row_for(root,name,code,key)
    except (OSError,ValueError,TypeError,KeyError,UnicodeError,csv.Error):return {}

def archive(root,code,asof):
    # D uploads are retained; E seed is a separate, historical public disclosure archive.
    out=M.load_snapshot(root,code,asof)
    if not re.fullmatch(r'[A-Z][A-Z0-9]{2}',code):return out
    p=Path(root)/'company_profile_v3318f3e2e'/f'{code}.json'
    try:
        if not p.is_file() or p.stat().st_size>200000:return out
        obj=json.loads(p.read_text(encoding='utf-8-sig'))
        if not isinstance(obj,dict) or obj.get('symbol')!=code:return out
        for k in ('identity','shareholders','ownership_groups','management','subsidiaries'):
            s=obj.get(k)
            if not isinstance(s,dict) or s.get('verified') is not True:continue
            if not M.day(s.get('as_of'),asof) or not M.day(s.get('published'),asof) or s['published']<s['as_of']:continue
            if not M.text(s.get('source')) or not M.safe_url(s.get('url')):continue
            prev=out.get(k,{})
            if not prev or (s['as_of'],s['published'])>(prev['as_of'],prev['published']):out[k]=s
    except (OSError,ValueError,TypeError,UnicodeError):pass
    return out

def basic(root,code,asof,cat=None):
    """Never infer an exchange from price, sector or symbol. MIN groups are reference only."""
    import research_data_v301 as R
    import watchlist as W
    p=R.profile(code,root); cat=cat if cat is not None else catalog(root,asof)
    entry=(cat or {}).get('stocks',{}).get(code)
    result={'name':M.text((entry or {}).get('name')) or (M.text(p.get('name')) if p.get('name')!=code else '') or code,
            'exchange':'HOSE' if entry is not None else '', 'exchange_date':(cat or {}).get('date','') if entry is not None else '', 'sector':'', 'sector_source':''}
    from listing_transfer_20261228 import CUTOVER, CODES
    if asof.isoformat()>=CUTOVER and code in CODES:
        from security_master import evidence
        ev=evidence(Path(root),asof.isoformat()).get(code,{})
        result.update(exchange=ev.get('exchange','') if ev.get('security_type')=='stock' else '',exchange_date=ev.get('evidence_date',''),exchange_source=ev.get('source',''))
    else:result['exchange_source']='SSI_PUBLIC_CATALOG' if entry is not None else ''
    groups=[g for g,syms in W.GROUPS.items() if code in syms and g not in R.EXCLUDED and g not in ('Đầu tư công',)]
    if len(groups)==1:result.update(sector=groups[0],sector_source='Rổ ngành MIN (tham khảo, không phải phân ngành chính thức)')
    elif len(groups)>1:result.update(sector=' / '.join(groups),sector_source='Nhiều rổ MIN (tham khảo)')
    elif p.get('sector'):result.update(sector=M.text(p['sector']),sector_source='BCTC lưu trữ (chưa xác định ngày phân ngành)')
    return result

def identity_fields(root,code,asof,snap):
    ident=snap.get('identity',{}); fields=ident.get('fields',{}); fields=fields if isinstance(fields,dict) else {}
    result={}
    def put(k,v,src,stamp='',url=''):
        if v is not None and v!='':result[k]={'value':v,'source':src,'date':stamp,'url':url}
    for k in FIELDS:
        v=fields.get(k)
        if k in ('charter_capital_bn','shares_outstanding','free_float_pct','foreign_room_pct'):
            v=M.numeric(v,100 if k.endswith('_pct') else None)
            if k=='shares_outstanding' and (v is not None and (v<=0 or not v.is_integer())):v=None
        elif k=='listed':v=M.day(v,asof)
        elif k=='website':v=M.safe_url(v)
        else:v=M.text(v)
        put(k,v,ident.get('source',''),ident.get('as_of',''),ident.get('url',''))
    # Reuse precisely the existing PHR shares evidence; not a new vendor observation.
    if code=='PHR':
        from stock_research_professional_v3171 import SHARES, TRADE_DAY, CONFIRMED_DAY, HOSE
        if M.day(CONFIRMED_DAY,asof) and (not result.get('shares_outstanding') or result['shares_outstanding']['date']<TRADE_DAY):
            put('shares_outstanding',SHARES,'HOSE / VSDC · hồ sơ MIN đã lưu; xác nhận 17/12/2026',TRADE_DAY,HOSE)
    # Undated manual quantities are not promoted to profile facts. Audit only, never a displayed current value.
    info=row(root,'thong_tin_chung.csv',code,'Mã')
    url=M.safe_url(info.get('Website'))
    if url and 'website' not in result:put('website',url,'thong_tin_chung.csv · tham chiếu chưa có ngày')
    return result

def audit(root,asof):
    cat=catalog(root,asof);codes=sorted((cat or {}).get('stocks',{})); counts={k:0 for k in ('name','exchange','sector','shares_outstanding','charter_capital_bn','shareholders','ownership_groups','management','subsidiaries')}; pilots={}
    for code in codes:
        b=basic(root,code,asof,cat);s=archive(root,code,asof);f=identity_fields(root,code,asof,s)
        flags={k:bool(b.get(k)) for k in ('name','exchange','sector')};flags.update({k:k in f for k in ('shares_outstanding','charter_capital_bn')});flags.update({k:bool(s.get(k)) for k in ('shareholders','ownership_groups','management','subsidiaries')})
        for k,v in flags.items():counts[k]+=v
        if code in PILOTS:pilots[code]=flags
    return {'asof':asof.isoformat(),'catalog_date':(cat or {}).get('date'),'catalog_count':len(codes),'coverage':counts,'pilots':pilots,'note':'Catalog observation, not certified listing universe. Sources are historical, no external requests.'}

def render_identity(st,code,root,asof,snap,dark):
    b=basic(root,code,asof);f=identity_fields(root,code,asof,snap)
    def show(k,places=None):
        r=f.get(k,{})
        v=r.get('value');return (M.fmt(v,places) if places is not None and v is not None else str(v) if v is not None else '—')
    def note(k):
        r=f.get(k,{});return ('Số liệu '+r['date']+' · '+r['source']) if r.get('date') else r.get('source','Chưa có nguồn phù hợp')
    st.markdown('**'+M.escape(code)+' · '+M.escape(str(f.get('legal_name',{}).get('value') or b['name']))+'**')
    st.caption((b['exchange']+' · '+b.get('exchange_source','')+' · '+b['exchange_date']+' (không xác nhận trạng thái giao dịch)' if b['exchange'] else 'Chưa có danh mục sàn đủ điều kiện')+' · '+(b['sector'] or 'Chưa phân nhóm')+' · '+b['sector_source'])
    cols=st.columns(4)
    for col,(key,label,places) in zip(cols,[('charter_capital_bn','Vốn điều lệ (tỷ)',2),('shares_outstanding','CP lưu hành',0),('free_float_pct','Free-float (%)',2),('foreign_room_pct','Room NN còn lại (%)',2)]):
        with col:
            with st.container(border=True):
                st.caption(label);st.markdown('**'+show(key,places)+'**');st.caption(note(key))
                if f.get(key,{}).get('url'):st.markdown('[Nguồn]('+f[key]['url']+')')
    with st.container(border=True):
        st.markdown('**Thông tin doanh nghiệp**')
        st.dataframe([{'Thông tin':label,'Giá trị':show(k),'Ngày số liệu':f.get(k,{}).get('date') or '—'} for k,label in [('founded','Năm thành lập'),('listed','Ngày niêm yết'),('headquarters','Trụ sở chính')]],hide_index=True,use_container_width=True)
        if f.get('website'):st.link_button('Website doanh nghiệp',f['website']['value'])
        if snap.get('identity'):M.source(st,snap['identity'])
        st.caption('Số liệu công bố lịch sử, không mặc định hiện hành. Không dùng số cổ phiếu thủ công không rõ ngày; cổ phiếu được phép chuyển nhượng không đồng nghĩa free-float. Room ngoại còn lại không phải tỷ lệ sở hữu nước ngoài.')
