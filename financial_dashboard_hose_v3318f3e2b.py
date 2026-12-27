"""Opt-in corporate dashboard, read-only pinned R2, no FA/TA dependencies."""
from datetime import date
from decimal import Decimal as D, InvalidOperation
from contextlib import closing
from copy import deepcopy
from pathlib import Path
import hashlib, json, tempfile, threading, time, re
import financial_warehouse_v3318f3 as W
import financial_dashboard_r2_v3318f3d as PHR
import financial_r2_v3318f3c as R
import financial_easy_read_v3318 as F

SOURCE_SHA='31cb3aaed20dbb14d10cdadfde2cbaf36cb5fb00c1ce358f56f49d4129ec3fee'
RELEASE='263ef323a91b367143b49d768430c54f5e614d4e3144c0413eee05df2196e16e'
PERIODS=tuple(f'{y}-Q{q}' for y in range(2024,2027) for q in range(1,5) if (y,q)<=(2026,3))
CATALOG=Path(__file__).with_name('financial_hose_scope_v3318f3e2b.json')
LOCK=threading.RLock(); _CACHE=None; _FAILURE=None

def scope():
    return frozenset(json.loads(CATALOG.read_text(encoding='utf8'))['corporate_symbols'])

def number(v,k):
    try:
        x=D(str(v[k]));return x if x.is_finite() and abs(x)<=D('1e20') else None
    except (KeyError,InvalidOperation,TypeError,ValueError):return None

def identity(v,positive,negative):
    a=[number(v,k) for k in positive];b=[number(v,k) for k in negative]
    return None not in a+b and abs(sum(a)-sum(b))<=D(1)

def equal(a,b):return a is not None and b is not None and abs(a-b)<=D(1)

def audit_symbol(c,code,asof):
    records={};dates={};data={k:{} for k in F.METRICS};excluded={};accepted=[]
    for n,p,d,v,sha in c.execute('SELECT statement,period,published,vals,sha FROM reports WHERE ticker=? AND period BETWEEN ? AND ? AND published<=? ORDER BY period,statement',(code,'2023-Q4',PERIODS[-1],asof.isoformat())):
        if sha!=SOURCE_SHA or n not in W.MAP or (n,p) in records:raise ValueError('Unexpected source or duplicate')
        records[n,p]=json.loads(v);dates[n,p]=d
    for p in PERIODS:
        i=records.get(('Income Statement.csv',p),{});b=records.get(('Balance Sheet.csv',p),{});f=records.get(('Cash Flow.csv',p),{})
        q=F.quarter(p);y,k=q;prior=f'{y if k>1 else y-1}-Q{k-1 if k>1 else 4}'
        pb=records.get(('Balance Sheet.csv',prior),{})
        tests={
          'Income Statement.csv': number(i,'isa3') is not None and number(i,'isa3')>0 and number(i,'isa22') is not None and identity(i,('isa3','isa4'),('isa5',)) and identity(i,('isa11','isa14'),('isa16',)),
          'Balance Sheet.csv': number(b,'bsa53') is not None and number(b,'bsa53')>0 and identity(b,('bsa1','bsa23'),('bsa53',)) and identity(b,('bsa54','bsa78'),('bsa53',)) and identity(b,('bsa55','bsa67'),('bsa54',)),
          'Cash Flow.csv': identity(f,('cfa18','cfa26','cfa34'),('cfa35',)) and identity(f,('cfa36','cfa35','cfa37'),('cfa38',)) and equal(number(f,'cfa38'),number(b,'bsa2')) and equal(number(f,'cfa36'),number(pb,'bsa2')),
        }
        # Cash opening and closing must agree with adjacent balance observations; no cumulative inference.
        tests['Cash Flow.csv'] &= tests['Balance Sheet.csv'] and bool(pb) and identity(pb,('bsa1','bsa23'),('bsa53',))
        for n,ok in tests.items():
            if not ok:excluded.setdefault(n,[]).append(p);continue
            vals=records[n,p];accepted.append(dates[n,p])
            for metric,keys in W.MAP[n].items():
                parts=[number(vals,x) for x in (keys if isinstance(keys,list) else [keys])]
                if None not in parts:data[metric][q]=sum(parts)/D(10**9)
    # Require 4 common quarterly IS/BS observations and a current Q3 2026 income/balance before enabling.
    required=('revenue','parent_profit','assets','equity');common=set.intersection(*(set(data[k]) for k in required))
    if len(common)<4 or (2026,3) not in common:return None
    meta={'symbol':code,'period_start':PERIODS[0],'period_end':PERIODS[-1],'latest_public_date':max(accepted),'points':sum(map(len,data.values())),'excluded':excluded,'release':RELEASE,'dashboard_source':'R2','common_quarters':len(common)}
    return data,meta

def audit_db(db,symbols,asof):
    with closing(R.readonly(db)) as c:
        if not c.execute('SELECT 1 FROM imports WHERE sha=?',(SOURCE_SHA,)).fetchone():raise ValueError('CSV provenance mismatch')
        if c.execute('SELECT count(*) FROM conflicts').fetchone()[0]:raise ValueError('Conflicting warehouse')
        out={}
        for code in sorted(symbols):
            result=audit_symbol(c,code,asof)
            if result is not None:out[code]=result
        return out

# Only fixed, non-secret diagnostic codes are retained per Streamlit session.
_STATUS_KEY='min_f3e2b1_fin_status'
_STATUS={
    'SCOPE_UNAVAILABLE':'Không đọc được danh mục mã tài chính đã kiểm kê.',
    'OUTSIDE_SCOPE':'Mã không thuộc danh mục tài chính doanh nghiệp đã kiểm kê.',
    'HOSE_NOT_ELIGIBLE':'Chưa xác nhận mã trong catalog HOSE hợp lệ (tối đa 7 ngày).',
    'CATALOG_ERROR':'Không kiểm tra được catalog HOSE.',
    'SECRETS_UNAVAILABLE':'Không đọc được cấu hình tài chính.',
    'HOSE_DISABLED':'Chưa bật cấu hình mở rộng tài chính HOSE (giá trị boolean true).',
    'DASHBOARD_DISABLED':'Dashboard tài chính chưa được bật.',
    'APPROVAL_REQUIRED':'Chưa đủ xác nhận quyền hiển thị hoặc bucket riêng tư.',
    'CONFIG_INVALID':'Cấu hình kết nối hoặc release chưa hợp lệ.',
    'RELEASE_MISMATCH':'Release cấu hình chưa khớp release được duyệt cho nhóm HOSE.',
    'ASOF_INVALID':'Ngày nghiên cứu chưa hợp lệ.',
    'R2_CLIENT_FAILED':'Không khởi tạo được kết nối đọc R2.',
    'R2_VERIFY_FAILED':'Không tải hoặc xác minh được release R2.',
    'R2_CHECKSUM_FAILED':'Release R2 không vượt qua kiểm tra toàn vẹn.',
    'R2_BASELINE_FAILED':'Release R2 không khớp schema, metadata hoặc mẫu đối chiếu PHR.',
    'R2_ACCESS_FAILED':'R2 từ chối truy cập hoặc không tìm thấy đối tượng.',
    'AUDIT_FAILED':'Không hoàn tất đối soát dữ liệu kho tài chính.',
    'PROVENANCE_FAILED':'Kho không khớp nguồn CSV đã kiểm kê hoặc có dữ liệu xung đột.',
    'SYMBOL_NOT_QUALIFIED':'Mã chưa có đủ kỳ doanh thu, lợi nhuận mẹ, tài sản và vốn chủ đủ điều kiện.',
    'READY':'Đã đọc release R2 và vượt kiểm tra nội bộ.',
    'ROUTE_NOT_RUN':'Chưa đi qua nhánh đọc tài chính HOSE.',
    'RENDER_NOT_ACTIVE':'Đã có dữ liệu nhưng dashboard chưa được hiển thị.',
    'STATUS_UNAVAILABLE':'Chưa nhận được trạng thái bộ đọc tài chính.',
}

def _record(st,code,status,retry=False):
    # No settings, URLs, credentials, exception messages, paths or source values.
    try:st.session_state[_STATUS_KEY]=(code,status if status in _STATUS else 'STATUS_UNAVAILABLE',bool(retry))
    except Exception:pass

def status_for(st,code):
    try:
        x=st.session_state.get(_STATUS_KEY)
        if isinstance(x,tuple) and len(x)==3 and x[0]==code and x[1] in _STATUS:
            return x[1],x[2] is True
    except Exception:pass
    return 'STATUS_UNAVAILABLE',False

def show_status(st,code,layout_active,rendered):
    if code in ('PHR','IDC'):return
    try:
        if code not in scope():return
    except Exception:
        st.caption('F3E2B1 · '+code+' · SCOPE_UNAVAILABLE · '+_STATUS['SCOPE_UNAVAILABLE']);return
    status,retry=status_for(st,code) if layout_active else ('ROUTE_NOT_RUN',False)
    if status=='READY' and not rendered:status='RENDER_NOT_ACTIVE'
    if rendered and status=='STATUS_UNAVAILABLE':return  # existing test doubles / no invented success
    label='F3E2B1 · '+code+' · '+status+' · '+_STATUS[status]
    if retry:label+=' Đang trong thời gian chống thử lại liên tục (120 giây).'
    if not rendered:label+=' Đang dùng nguồn/giao diện dự phòng.'
    st.caption(label)

def _fetch_failure(exc):
    # Classify only known static error strings; never display the exception itself.
    if isinstance(exc,ValueError):
        reason=str(exc)
        if reason in ('Manifest checksum mismatch','Remote checksum mismatch','Remote size mismatch','Remote size overflow','Invalid size'):
            return 'R2_CHECKSUM_FAILED'
        if reason in ('PHR baseline mismatch','Downloaded metadata mismatch','Unexpected warehouse schema','Empty, future-dated or conflicting warehouse','Unsupported manifest','Invalid metadata'):
            return 'R2_BASELINE_FAILED'
    try:
        if getattr(exc,'response',{}).get('ResponseMetadata',{}).get('HTTPStatusCode') in (401,403,404):return 'R2_ACCESS_FAILED'
    except Exception:pass
    return 'R2_VERIFY_FAILED'

def load(st,code,asof):
    global _CACHE,_FAILURE
    def stop(reason,retry=False):
        _record(st,code,reason,retry);return None
    if code in ('PHR','IDC'):return None
    try:
        if code not in scope():return stop('OUTSIDE_SCOPE')
    except Exception:return stop('SCOPE_UNAVAILABLE')
    try:
        from stock_research_hose_v3318f3e2 import eligible
        if not eligible(code):return stop('HOSE_NOT_ELIGIBLE')
    except Exception:return stop('CATALOG_ERROR')
    try:
        raw=st.secrets;dash=raw.get('financial_dashboard',{})
        if dash.get('hose_corporate_enabled') is not True:return stop('HOSE_DISABLED')
        if dash.get('enabled') is not True:return stop('DASHBOARD_DISABLED')
        if dash.get('display_rights_confirmed') is not True or dash.get('private_bucket_confirmed') is not True:return stop('APPROVAL_REQUIRED')
    except Exception:return stop('SECRETS_UNAVAILABLE')
    try:
        cfg=PHR.settings(raw)
        if cfg is None:return stop('CONFIG_INVALID')
        c,release=cfg
        if release!=RELEASE:return stop('RELEASE_MISMATCH')
        config_key=hashlib.sha256(R.canonical(c)).hexdigest()
    except Exception:return stop('CONFIG_INVALID')
    try:
        day=min(asof,PHR.today_vn());key=(config_key,release,day.isoformat())
    except Exception:return stop('ASOF_INVALID')
    def from_cache(results):
        result=results.get(code)
        if result is None:return stop('SYMBOL_NOT_QUALIFIED')
        _record(st,code,'READY');return deepcopy(result)
    with LOCK:
        if _CACHE is not None and _CACHE[0]==key:return from_cache(_CACHE[1])
        if _FAILURE is not None and _FAILURE[0]==key and time.monotonic()-_FAILURE[1]<120:return stop(_FAILURE[2],True)
        stage='R2_CLIENT_FAILED'
        try:
            with tempfile.TemporaryDirectory(prefix='min-hose-fin-') as td, closing(R.client(c)) as s3:
                stage='R2_VERIFY_FAILED'
                db=Path(td)/'warehouse.sqlite';R.fetch(s3,c['bucket'],release,db,F.CSV_EXTRACT)
                stage='AUDIT_FAILED'
                result=audit_db(db,scope(),day)
        except Exception as exc:
            reason=stage
            if stage=='R2_VERIFY_FAILED':reason=_fetch_failure(exc)
            elif stage=='AUDIT_FAILED' and isinstance(exc,ValueError) and str(exc) in ('CSV provenance mismatch','Conflicting warehouse','Unexpected source or duplicate'):reason='PROVENANCE_FAILED'
            _FAILURE=(key,time.monotonic(),reason);return stop(reason)
        _CACHE=(key,result);_FAILURE=None;return from_cache(result)

def render(st,code,result,dark=True):
    if result is None or code not in scope() or code in ('PHR','IDC'):return False
    d,m=result
    if m['symbol']!=code:raise ValueError('Symbol mismatch')
    from financial_premium_v3318f1b import render_data
    st.caption('Vietcap · R2 · '+str(m['points'])+' điểm qua kiểm tra nội bộ · release '+m['release'][:12]+' · chưa đối chiếu độc lập toàn bộ BCTC/phạm vi hợp nhất; không dùng cho FA, định giá, backtest. Dữ liệu tĩnh.')
    if m['excluded']:
        with st.expander('Kỳ thiếu hoặc không đạt đối soát nội bộ'):
            for n,ps in m['excluded'].items():st.caption(n+': '+', '.join(ps))
            st.caption('Không cộng Năm/TTM qua kỳ thiếu; không thay bằng 0.')
    return render_data(st,code,d,m,'Vietcap · R2 · nghiên cứu nội bộ',dark=dark,interactive=True)

# Reuse approved profile texts and existing dated sector metrics; never estimate unknown mix.
def render_business(st,code,official,dark,root,asof,groups):
    from html import escape
    from stock_research_presentation_v3318f3e1b import _wrap,_cards
    from stock_research_dashboard_v3064 import sector_rows,sector_key
    from stock_foundation_v310 import fmt_vn
    from stock_company_research_v312 import SECTORS
    if not official or code in ('PHR','IDC'):return False
    key=sector_key(code,groups);rows=sector_rows(code,root,asof,key)
    rules={'FPT':('FPT','2026-10-21','khối Công nghệ chiếm 89% doanh thu',89,'Khối Công nghệ'),
           'HPG':('Hòa Phát','2026-10-29','thép đóng góp 97% doanh thu',97,'Thép')}
    r=rules.get(code);valid=bool(r and official.get('source')==r[0] and official.get('published')==r[1] and r[2] in official.get('text',''))
    if not rows and not valid:return False
    cards=[(v['metric'],'<b style="font-size:21px">'+escape(fmt_vn(v['value']))+'</b><small>'+escape(v['period']+' · '+v['source']+' · '+v['published'])+'</small>') for v in rows[:6]]
    mix=''
    if valid:
        share=r[3];name=escape(r[4]);other=100-share
        cards.append(('Tỷ trọng doanh thu · 9T/2026','<b style="font-size:21px">'+str(share)+'%</b><small>'+name+'</small>'))
        bg='#233242' if dark else '#f4f7fa'
        mix=f'<div class="min-e1b-card"><b>Cơ cấu doanh thu · 9T/2026</b><div role="img" aria-label="{name} {share}%; còn lại {other}%" style="margin:12px auto;width:142px;height:142px;border-radius:50%;background:conic-gradient(#51c9a8 0 {share}%,#88acf5 {share}% 100%);display:grid;place-items:center"><div style="width:102px;height:102px;border-radius:50%;display:grid;place-items:center;background:{bg};font-size:25px;font-weight:700">{share}%</div></div><div>{name}: {share}%</div><div>Doanh thu còn lại: {other}%</div><small>Phần còn lại tính từ tỷ trọng công bố, chưa phân tách từng mảng.</small></div>'
    watch=SECTORS.get(key,())
    drivers='<div class="min-e1b-card"><b>Động lực & yếu tố theo dõi</b>'+''.join('<p>'+escape(t)+'</p>' for t in watch)+'<small>Khung nghiên cứu ngành, không phải dự báo doanh nghiệp.</small></div>' if watch else ''
    st.html(_wrap('<div>'+escape(official['text'])+'</div>'+_cards(cards)+('<div class="min-e1b-pair">'+mix+drivers+'</div>' if mix and drivers else mix+drivers),dark))
    return True
