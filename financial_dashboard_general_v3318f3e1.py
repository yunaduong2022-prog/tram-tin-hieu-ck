"""Opt-in IDC research pilot. Read-only immutable R2 release; no FA inputs.
Audit pins the examined vendor rows by digest, not hardcoded financial values.
Consolidated scope is partially corroborated, not certified for every quarter.
"""
import hashlib,json,sqlite3,tempfile,threading,time
from contextlib import closing
from copy import deepcopy
from datetime import date
from decimal import Decimal as D
from pathlib import Path
import financial_easy_read_v3318 as F
import financial_dashboard_r2_v3318f3d as PHR
import financial_r2_v3318f3c as R
import financial_warehouse_v3318f3 as W

PERIODS=tuple(f'{y}-Q{q}' for y in range(2024,2027) for q in range(1,5) if (y,q)<=(2026,3))
APPROVED_RELEASE='263ef323a91b367143b49d768430c54f5e614d4e3144c0413eee05df2196e16e'
IDC_DIGEST='f293878f8a46c27500d36d2afd45223ecc22fa0e7863cb240dbee4bad65d919f'
LOCK=threading.RLock(); _CACHE=None; _FAILURE=None

def rows_for(db,code,asof):
    if code!='IDC':raise ValueError('Unsupported pilot symbol')
    with closing(sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro',uri=True)) as c:
        return [(n,p,d,json.loads(v)) for n,p,d,v in c.execute('SELECT statement,period,published,vals FROM reports WHERE ticker=? AND period BETWEEN ? AND ? AND published<=? ORDER BY statement,period',(code,PERIODS[0],PERIODS[-1],asof.isoformat())) if p in PERIODS]

def rows_digest(rows):
    return hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()

def audit_rows(rows,asof,expected_digest=IDC_DIGEST):
    if rows_digest(rows)!=expected_digest:raise ValueError('IDC reviewed data mismatch')
    records={}
    for n,p,day,v in rows:
        if n not in W.MAP or p not in PERIODS or date.fromisoformat(day)>asof or (n,p) in records:raise ValueError('Invalid IDC record')
        records[n,p]=(day,v)
    if len(records)!=len(PERIODS)*3:raise ValueError('Incomplete IDC pilot')
    data={k:{} for k in F.METRICS};excluded=[];prior=None
    def num(v,k):
        x=D(v[k]);
        if not x.is_finite():raise ValueError('Invalid number')
        return x
    for p in PERIODS:
        i=records['Income Statement.csv',p][1];b=records['Balance Sheet.csv',p][1];f=records['Cash Flow.csv',p][1]
        checks=(num(i,'isa3')+num(i,'isa4')-num(i,'isa5'),num(i,'isa11')+num(i,'isa14')-num(i,'isa16'),num(b,'bsa1')+num(b,'bsa23')-num(b,'bsa53'),num(b,'bsa54')+num(b,'bsa78')-num(b,'bsa53'),num(b,'bsa55')+num(b,'bsa67')-num(b,'bsa54'))
        if any(checks):raise ValueError('IDC income or balance identity failed')
        # Verify standalone cash period using opening/closing balance, not merely labels.
        cashchecks=(num(f,'cfa18')+num(f,'cfa26')+num(f,'cfa34')-num(f,'cfa35'),num(f,'cfa36')+num(f,'cfa35')+num(f,'cfa37')-num(f,'cfa38'),num(f,'cfa38')-num(b,'bsa2'))
        if prior is not None:cashchecks+= (num(f,'cfa36')-prior,)
        prior=num(f,'cfa38'); bad=any(cashchecks)
        if bad:excluded.append(p)
        for n,metrics in W.MAP.items():
            if n=='Cash Flow.csv' and bad:continue
            vals=records[n,p][1]
            for k,keys in metrics.items():
                ks=keys if isinstance(keys,list) else [keys]
                if any(vals.get(x) is None for x in ks):continue
                data[k][F.quarter(p)]=sum(num(vals,x) for x in ks)/D(10**9)
    meta={'dashboard_source':'R2','period_start':PERIODS[0],'period_end':PERIODS[-1],'latest_public_date':max(d for n,p,d,v in rows),'points':sum(map(len,data.values())),'excluded_cash':excluded,'symbol':'IDC'}
    return data,meta

def read_verified(s3,bucket,release,asof,baseline=F.CSV_EXTRACT):
    with tempfile.TemporaryDirectory(prefix='min-idc-') as td:
        db=Path(td)/'warehouse.sqlite';R.fetch(s3,bucket,release,db,baseline)
        d,m=audit_rows(rows_for(db,'IDC',asof),asof);m['release']=release;return d,m

def load(st,code):
    global _CACHE,_FAILURE
    if code!='IDC':return None
    try:
        raw=st.secrets
        if raw.get('financial_dashboard',{}).get('idc_pilot_enabled') is not True:return None
        cfg=PHR.settings(raw)
        if cfg is None:return None
        c,release=cfg
        if release!=APPROVED_RELEASE:return None
    except Exception:return None
    asof=PHR.today_vn();key=(hashlib.sha256(R.canonical(c)).hexdigest(),release,asof.isoformat())
    with LOCK:
        if _CACHE is not None and _CACHE[0]==key:return deepcopy(_CACHE[1])
        if _FAILURE is not None and _FAILURE[0]==key and time.monotonic()-_FAILURE[1]<120:return None
        try:
            with closing(R.client(c)) as s3: result=read_verified(s3,c['bucket'],release,asof)
        except Exception:
            _FAILURE=(key,time.monotonic());return None
        _CACHE=(key,deepcopy(result));_FAILURE=None;return result

def render(st,code,dark=True,result=None):
    if code!='IDC':return False
    if result is None:result=load(st,code)
    if result is None:return False
    from financial_premium_v3318f1b import render_data
    d,m=result
    st.caption('Thử nghiệm IDC · Đã kiểm tra tính toàn vẹn và quan hệ kế toán; mới đối chiếu một phần với nguồn công bố, chưa xác minh độc lập toàn bộ kỳ/phạm vi hợp nhất. Không dùng cho FA, định giá hay backtest.')
    if m['excluded_cash']:st.warning('Lưu chuyển tiền tệ chưa đối soát: '+', '.join(m['excluded_cash'])+'. Ẩn 3 chỉ tiêu tiền của kỳ này, không cộng Năm/TTM qua kỳ thiếu.')
    return render_data(st,'IDC',d,m,'Vietcap · R2 · IDC thử nghiệm · '+str(m['points'])+' điểm qua kiểm tra nội bộ · release '+m['release'][:12]+' · chưa tự cập nhật.',dark=dark,interactive=True)
