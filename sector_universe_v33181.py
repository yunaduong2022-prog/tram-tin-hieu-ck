"""Current research universe only. No network, price/FA/TA mutation or legacy watchlist fallback.
A catalog observation is not proof of active listing; an EOD row is not proof of exchange.
Source labels are normalized by taxonomy, never by ticker/name inference.
"""
from __future__ import annotations
import csv, json, re, unicodedata
from collections import defaultdict, Counter
from datetime import date, datetime
from pathlib import Path

UNKNOWN='Chưa xác định'
UNMAPPED='Chưa chuẩn hóa ngành'
NO_CHILD='Chưa phân nhóm'
BOARDS={'HOSE','HNX','UPCOM'}

def norm(v):
    s=unicodedata.normalize('NFKD',str(v or '').strip().casefold()).replace('đ','d')
    return ' '.join(re.sub(r'[^a-z0-9]+',' ',''.join(c for c in s if not unicodedata.combining(c))).split())
def symbol(v):
    s=str(v or '').strip().upper()
    return s if re.fullmatch(r'[A-Z][A-Z0-9]{2}',s) else ''
def day(v):
    if isinstance(v,datetime): return v.date()
    if isinstance(v,date): return v
    s=str(v or '').strip()
    for fmt in ('%Y-%m-%d','%d/%m/%Y','%d-%m-%Y','%Y-%m-%d %H:%M:%S','%Y-%m-%dT%H:%M:%S'):
        try:return datetime.strptime(s,fmt).date()
        except ValueError:pass
    # Explicit full ISO date-time only; never guess missing year or use fiscal quarter.
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}[T ].+',s):
        try:return datetime.fromisoformat(s.replace('Z','+00:00')).date()
        except ValueError:pass
    return None

def value(row,*keys):
    for k in keys:
        if k in row:
            s=str(row[k] or '').strip()
            if s and s.casefold() not in {'nan','none','null','-','—','n/a'}:return s
    return ''

# Labels, not tickers. A parent alone is not evidence of a specific child.
TAX={}
def register(parent,child,labels):
    for label in labels.split('|'):
        k=norm(label)
        if k in TAX and TAX[k]!=(parent,child):raise ValueError('taxonomy conflict '+label)
        TAX[k]=(parent,child)
def parent(p,labels):register(p,NO_CHILD,p+'|'+labels)
def child(p,c,labels):register(p,c,c+'|'+labels)
parent('Công nghệ – Viễn thông','Công nghệ|Công nghệ viễn thông|Công nghệ thông tin và viễn thông|Technology & Telecommunications|Technology and Telecommunications')
child('Công nghệ – Viễn thông','Công nghệ thông tin','CNTT|Dịch vụ CNTT|Phần mềm|Software|IT services|Information technology')
child('Công nghệ – Viễn thông','Viễn thông & hạ tầng viễn thông','Viễn thông|Dịch vụ viễn thông|Hạ tầng viễn thông|Telecommunications|Telecom')
child('Công nghệ – Viễn thông','Công nghệ & nội dung số','Nội dung số|Dịch vụ số|Digital content')
child('Công nghệ – Viễn thông','Điện tử & hạ tầng công nghệ','Hạ tầng công nghệ|Điện tử|Technology hardware')
parent('Bất động sản','Real estate|BĐS')
child('Bất động sản','BĐS dân cư','Bất động sản dân cư|Nhà ở|Residential real estate')
child('Bất động sản','BĐS khu công nghiệp','Bất động sản khu công nghiệp|Khu công nghiệp|BĐS KCN|Industrial parks')
child('Bất động sản','BĐS thương mại','Bất động sản thương mại|Commercial real estate')
parent('Vật liệu xây dựng','VLXD|Construction materials')
child('Vật liệu xây dựng','Đá xây dựng','Đá|Construction stone')
child('Vật liệu xây dựng','Xi măng','Cement')
child('Vật liệu xây dựng','Gạch & vật liệu khác','Gạch|Gạch ốp lát')
parent('Thép','Sắt thép|Steel')
child('Thép','Thép xây dựng','Construction steel')
child('Thép','Tôn mạ & ống thép','Tôn mạ|Ống thép')
parent('Điện','Năng lượng điện|Sản xuất điện|Utilities electricity')
child('Điện','Thủy điện','Hydropower')
child('Điện','Nhiệt điện','Thermal power|Điện than|Điện khí')
child('Điện','Điện tái tạo','Điện gió|Điện mặt trời|Renewable power')
parent('Dầu khí','Oil & gas|Oil and gas')
child('Dầu khí','Thượng nguồn','Dầu khí thượng nguồn|Upstream oil gas')
child('Dầu khí','Trung nguồn','Dầu khí trung nguồn|Midstream oil gas')
child('Dầu khí','Hạ nguồn','Dầu khí hạ nguồn|Downstream oil gas')
parent('Cao su','Rubber')
child('Cao su','Cao su tự nhiên','Natural rubber')
child('Cao su','Săm lốp','Lốp xe|Tires')
parent('Thực phẩm','Nông nghiệp & thực phẩm|Thực phẩm và đồ uống|Food & beverage|Food products')
child('Thực phẩm','Sữa','Dairy')
child('Thực phẩm','Đường','Sugar')
child('Thực phẩm','Thịt & chăn nuôi','Chăn nuôi|Thịt|Livestock')
child('Thực phẩm','Đồ uống','Beverages')
child('Thực phẩm','Thực phẩm chế biến','Processed foods')
parent('Thủy sản','Seafood|Aquaculture')
child('Thủy sản','Cá tra','Pangasius')
child('Thủy sản','Tôm','Shrimp')
parent('Vận tải – Logistics','Vận tải|Logistics|Transportation|Transport & logistics')
child('Vận tải – Logistics','Cảng biển','Ports')
child('Vận tải – Logistics','Vận tải biển','Vận tải biển hàng hóa|Shipping')
child('Vận tải – Logistics','Hàng không','Airlines')
child('Vận tải – Logistics','Bưu chính & logistics','Bưu chính|Chuyển phát|Postal services')
parent('Hóa chất','Chemicals')
child('Hóa chất','Phân bón','Fertilizers')
child('Hóa chất','Hóa chất cơ bản','Basic chemicals')
child('Hóa chất','Hóa chất chuyên dụng','Specialty chemicals')
for p,aliases in [('Ngân hàng','Banks|Banking'),('Chứng khoán','Securities|Brokerage'),('Bảo hiểm','Insurance'),('Tài chính phi ngân hàng','Non-bank financials'),('Bán lẻ','Retail'),('Khai khoáng','Mining'),('Dược phẩm','Pharmaceuticals'),('May mặc','Dệt may|Textiles & apparel'),('Xây dựng','Construction'),('Hàng công nghiệp','Industrials|Industrial goods'),('Hàng tiêu dùng','Consumer goods'),('Nhựa','Plastics'),('Hạ tầng giao thông','Transport infrastructure'),('Đa ngành','Conglomerates')]:parent(p,aliases)
THEMES={norm(x) for x in ('Họ Vingroup','Họ Gelex','Đầu tư công','VN30','Danh mục cũ của bạn')}

def classification(label,sub=''):
    if norm(label) in THEMES or not norm(label):return None
    p=TAX.get(norm(label))
    if not p:return (UNMAPPED,NO_CHILD)
    q=TAX.get(norm(sub))
    if q and q[0]==p[0] and q[1]!=NO_CHILD:return q
    return p

def table(path):
    if not path.is_file():return [],[]
    with path.open(encoding='utf-8-sig',newline='') as f:
        r=csv.DictReader(f)
        fields=[str(k).strip() for k in (r.fieldnames or [])]
        if len(fields)!=len(set(fields)):raise ValueError('duplicate CSV headers')
        return fields,[{str(k).strip():v for k,v in x.items() if k is not None} for x in r]

def board(v):
    s=norm(v).replace(' ','').upper()
    return 'HOSE' if s in ('HOSE','HSX') else s if s in BOARDS else ''

def status(v):
    k=norm(v)
    return {'delisted':'delisted','huy niem yet':'delisted','suspended':'suspended','tam ngung giao dich':'suspended','active':'active','dang giao dich':'active'}.get(k,'unknown')

def raw_symbols(raw,asof):
    """Observed symbols only; no cap/volume filter. A valid positive close is price evidence."""
    import pandas as pd
    if raw is None or not {'Mã','Ngày','Giá đóng cửa'}<=set(raw.columns):return set(),set()
    s=raw['Mã'].astype(str).str.strip().str.upper(); v=pd.to_numeric(raw['Giá đóng cửa'],errors='coerce')
    d=raw['Ngày']
    if pd.api.types.is_datetime64_any_dtype(d): ds=d.dt.strftime('%Y-%m-%d').fillna('')
    else:
        # Convert unique date labels, not every row of a large history archive.
        dates={k:(parsed.isoformat() if (parsed:=day(k)) else '') for k in d.dropna().unique()}; ds=d.map(dates).fillna('')
    good=s.str.fullmatch(r'[A-Z][A-Z0-9]{2}',na=False)&v.gt(0)&v.lt(float('inf'))&ds.le(asof.isoformat())&ds.ne('')
    return set(s[good]),set(s[good&ds.eq(asof.isoformat())])

def build(root,asof,observed=(),priced=(),listing_rows=(),*,current_snapshot=False):
    root=Path(root); asof=day(asof); listing_rows=list(listing_rows)
    if asof is None:raise ValueError('asof required')
    codes={symbol(s) for s in observed if symbol(s)}; priced={symbol(s) for s in priced if symbol(s)}
    names={}; evidence=defaultdict(list); listings=defaultdict(list); finance=set(); audit={}; issues=[]
    diagnostics=defaultdict(Counter); raw_labels=defaultdict(Counter); board_hints=defaultdict(set); invalid_date_samples=defaultdict(set)
    def read(rel):
        try:fields,rows=table(root/rel)
        except (OSError,UnicodeError,csv.Error,ValueError) as e:
            issues.append(rel+': '+type(e).__name__); fields,rows=[],[]
        audit[rel]={'columns':fields,'rows':len(rows)}
        return rows
    def add(s,label,sub,src,stamp,explicit_child=False):
        raw_labels[src][label]+=1
        p=classification(label,sub)
        if not p:return
        diagnostics[src]['unmapped_label' if p[0]==UNMAPPED else 'mapped_label']+=1
        if p[0]!=UNMAPPED and p[1]==NO_CHILD and explicit_child and sub and norm(sub) not in THEMES and norm(sub)!=norm(label):
            # Explicit source hierarchy can carry a new child label without guessing.
            if norm(sub) not in TAX:p=(p[0],sub.strip())
        evidence[s].append((src,stamp,p,label))
    for r in read('company_directory.csv'):
        s=symbol(value(r,'symbol','ticker','Mã','Mã CP')); dt=day(value(r,'as_of','asof','updated_at','effective_from','observed_date','Cập nhật'))
        if not s or (dt and dt>asof):continue
        codes.add(s); nm=value(r,'company_name','name_vi','Tên công ty')
        if nm:names.setdefault(s,set()).add(nm)
        # Undated directory labels are visible as such, not historical evidence.
        l1=value(r,'sector_l1','industry_level1','sector_level1','industry','Ngành'); l2=value(r,'sector_l2','industry_level2','sector_level2','Nhóm ngành cấp 2')
        if l1 and (dt or current_snapshot):add(s,l1,l2,'company_directory.csv',dt,True)
        ex=board(value(r,'exchange','Sàn'))
        if dt and ex:listings[s].append((dt,ex,status(value(r,'listing_status')),'company_directory.csv', 'stock' if value(r,'security_type')=='stock' else 'unknown'))
    for r in read('xep_hang_nganh.csv'):
        src='xep_hang_nganh.csv'
        ids={symbol(value(r,k)) for k in ('Mã CP','Mã','Mã CK','symbol','ticker') if value(r,k)}
        if len(ids)!=1 or '' in ids:
            diagnostics[src]['invalid_or_conflicting_symbol']+=1;continue
        s=next(iter(ids)); label=value(r,'Ngành'); sub=value(r,'Nhóm trong app')
        date_values=[value(r,k) for k in ('Cập nhật','Cập nhật nguồn','observed_date','as_of') if value(r,k)]
        dates={day(v) for v in date_values}
        if len(dates)>1:
            diagnostics[src]['conflicting_dates']+=1;continue
        dt=next(iter(dates),None)
        if date_values and not dt:
            diagnostics[src]['invalid_date']+=1
            if len(invalid_date_samples[src])<8:invalid_date_samples[src].update(v[:80] for v in date_values)
            continue
        if dt and dt>asof:
            diagnostics[src]['after_asof']+=1;continue
        if not dt and not current_snapshot:
            diagnostics[src]['undated_skipped']+=1;continue
        diagnostics[src]['dated_rows' if dt else 'undated_current_rows']+=1
        codes.add(s)
        if label:add(s,label,sub,src,dt)
    # Optional existing provider export, explicitly dated and scoped to stocks. Not created by this code.
    for r in read('widata_sector_membership.csv'):
        s=symbol(value(r,'symbol')); dt=day(value(r,'observed_date'))
        if not s or not dt or dt>asof or value(r,'security_type')!='stock':continue
        codes.add(s); add(s,value(r,'sector_l1'),value(r,'sector_l2'),'widata_sector_membership.csv',dt,True)
        ex=board(value(r,'exchange'))
        if ex:listings[s].append((dt,ex,status(value(r,'listing_status')),'widata_sector_membership.csv','stock'))
    for entry in listing_rows:
        # security_listing.observations returns (symbol, evidence_dict).
        # Also accept direct dictionary rows for callers of build().
        if isinstance(entry, dict):
            r=entry
        elif isinstance(entry, (tuple, list)) and len(entry)==2 and isinstance(entry[1], dict):
            key,r=entry
            if not symbol(key) or symbol(key)!=symbol(r.get('symbol')):
                raise ValueError('listing observation symbol mismatch')
        else:
            raise ValueError('unsupported listing observation shape')
        s=symbol(r.get('symbol')); dt=day(r.get('evidence_date')); ex=board(r.get('exchange')); typ=r.get('security_type')
        if not s or not dt or dt>asof or not ex or typ not in ('stock','other','unknown'):continue
        if typ=='stock':codes.add(s)
        listings[s].append((dt,ex,status(r.get('listing_status')),str(r.get('source') or 'listing'),typ))
    for r in read('bctc.csv'):
        src='bctc.csv'; s=symbol(value(r,'Mã','Mã CP','Mã CK','symbol','ticker'))
        if not s:continue
        # Fiscal period is not a classification observation date. An undated BCTC
        # label is useful in the current catalog only, never a historical proof.
        stamp=value(r,'Cập nhật nguồn','Cập nhật','observed_date','as_of');dt=day(stamp)
        if (stamp and not dt) or (dt and dt>asof):
            diagnostics[src]['invalid_or_future_date']+=1;continue
        finance.add(s)
        if not dt and not current_snapshot:continue
        codes.add(s)
        label=value(r,'Ngành');sub=value(r,'Nhóm ngành cấp 2')
        if label:
            diagnostics[src]['dated_rows' if dt else 'undated_current_rows']+=1
            add(s,label,sub,src,dt)
        ex=board(value(r,'Sàn','exchange'))
        if ex:board_hints[s].add(ex) # Snapshot hint, not listing authority.
    diagnostics['security_listing']['observations_received']=len(listing_rows)
    diagnostics['security_listing']['symbols_with_listing_evidence']=len(listings)
    for records in listings.values():
        for entry in records:diagnostics['security_listing']['source:'+entry[3]]+=1
    for folder in ('security_catalog_daily','security_catalog_fastconnect_daily'):
        diagnostics['security_listing'][folder+'_files']=sum(1 for p in (root/folder).glob('*.json'))
    result=[]; excluded=[]
    for s in sorted(codes):
        ls=listings[s]; latest=max((x[0] for x in ls),default=None); top=[x for x in ls if x[0]==latest]
        # Dated events are hints, not authority for current listing/board.
        verified=[x for x in top if x[3]!='DATED_LISTING_EVENT_HINT']
        kinds={x[4] for x in verified if x[4]!='unknown'}
        states={x[2] for x in verified if x[2]!='unknown'}
        if kinds=={'other'} or states=={'delisted'}:
            excluded.append({'symbol':s,'reason':'non_stock' if kinds=={'other'} else 'delisted','date':str(latest)});continue
        exs={x[1] for x in verified}; ex=next(iter(exs)) if len(exs)==1 else UNKNOWN
        st=next(iter(states)) if len(states)==1 else 'unknown'
        # Only latest dated rows within each source. Keep cross-source conflicts visible.
        es=evidence[s]; picked=[]
        for src in sorted({e[0] for e in es}):
            same=[e for e in es if e[0]==src]; dt=max((e[1] for e in same if e[1]),default=None)
            picked.extend(e for e in same if e[1]==dt)
        mapped=[e for e in picked if e[2][0]!=UNMAPPED]; parents={e[2][0] for e in mapped}
        p=UNKNOWN;c=NO_CHILD; state='missing'
        if len(parents)>1:state='conflict'
        elif len(parents)==1:
            p=next(iter(parents)); children={e[2][1] for e in mapped if e[2][1]!=NO_CHILD}
            c=next(iter(children)) if len(children)==1 else NO_CHILD
            state='child_conflict' if len(children)>1 else 'classified'
            # Unknown source taxonomy is not confirmation of a conflicting parent.
        elif picked:p=UNMAPPED;state='unmapped'
        if len(kinds)>1 or len(states)>1:state='listing_conflict';p=UNKNOWN;c=NO_CHILD
        if state=='classified' and mapped and not any(e[1] for e in mapped):state='snapshot_undated'
        result.append({'symbol':s,'name':' / '.join(sorted(names.get(s,()))),'parent':p,'child':c,'classification':state,'has_dated_sector_evidence':any(e[1] for e in mapped),'exchange':ex,'exchange_snapshot_hint':' / '.join(sorted(board_hints[s])),'listing_status':st,'listing_date':str(latest or ''),'exchange_conflict':len(exs)>1,'listing_sources':'; '.join(sorted({x[3] for x in top})),'price_asof':s in priced,'price_history':s in observed,'bctc_record':s in finance,'sources':'; '.join(sorted({e[0] for e in picked})),'source_dates':'; '.join(sorted({str(e[1] or 'undated') for e in picked})),'source_labels':'; '.join(sorted({e[3] for e in picked}))})
    return {'asof':asof.isoformat(),'rows':result,'excluded':excluded,'inputs':audit,'issues':issues,'source_diagnostics':{k:dict(v) for k,v in diagnostics.items()},'source_labels':{k:dict(v) for k,v in raw_labels.items()},'invalid_date_samples':{k:sorted(v) for k,v in invalid_date_samples.items()}}

def groups(universe,parent_name=None):
    out=defaultdict(list)
    for r in universe['rows']:
        if r['parent'] in (UNKNOWN,UNMAPPED):continue
        if parent_name is not None and r['parent']!=parent_name:continue
        out[r['parent'] if parent_name is None else r['child']].append(r['symbol'])
    return {k:sorted(v) for k,v in sorted(out.items())}

def summary(u):
    rows=u['rows']; counts=Counter(r['classification'] for r in rows)
    return {'asof':u['asof'],'total_candidates':len(rows),'classified':sum(r['parent'] not in (UNKNOWN,UNMAPPED) for r in rows),'price_asof':sum(r['price_asof'] for r in rows),'bctc_record':sum(r['bctc_record'] for r in rows),'excluded':len(u['excluded']),'classification':dict(counts),'exchange':dict(Counter(r['exchange'] for r in rows)),'parents':{k:len(v) for k,v in groups(u).items()},'tech':groups(u).get('Công nghệ – Viễn thông',[]),'inputs':u['inputs'],'issues':u['issues'],'dated_or_mixed_classified':sum(r['parent'] not in (UNKNOWN,UNMAPPED) and r['has_dated_sector_evidence'] for r in rows),'snapshot_undated_only':sum(r['parent'] not in (UNKNOWN,UNMAPPED) and not r['has_dated_sector_evidence'] for r in rows),'invalid_date_samples':u['invalid_date_samples'],'source_diagnostics':u['source_diagnostics'],'source_labels':u['source_labels'],'exchange_snapshot_hints':dict(Counter(r['exchange_snapshot_hint'] for r in rows if r['exchange_snapshot_hint']))}

def from_raw(raw,asof,root=None):
    root=Path(root) if root else Path(__file__).resolve().parent/'data'; d=day(asof)
    observed,priced=raw_symbols(raw,d)
    issues=[]
    try:
        from security_listing import observations
        ls=observations(root,d.isoformat())
    except (ImportError,OSError,ValueError,TypeError,KeyError) as e:
        ls=[];issues.append('security_listing: '+type(e).__name__)
    # Undated source labels are allowed only for the current raw snapshot.
    current=False
    if raw is not None and 'Ngày' in raw.columns:
        latest=max((x for v in raw['Ngày'].dropna().unique() if (x:=day(v))),default=None)
        current=(latest==d)
    u=build(root,d,observed,priced,ls,current_snapshot=current);u['issues'].extend(issues);return u

if __name__=='__main__':
    import sys, pandas as pd
    root=Path(__file__).resolve().parent/'data'
    raw=pd.read_csv(root/'eod_prices.csv',usecols=['Mã','Ngày','Giá đóng cửa'])
    dates=[day(x) for x in raw['Ngày'].dropna().unique()]; d=max(x for x in dates if x)
    u=from_raw(raw,d,root); r=summary(u)
    print('V33181_ACTUAL_COVERAGE',json.dumps(r,ensure_ascii=True))
    if len(sys.argv)>1:
        # Header-only inventory to locate existing provider sources, not scan credentials or arbitrary files.
        hints=[]
        for path in sorted(root.rglob('*.csv')):
            rel=path.relative_to(root).as_posix()
            if not re.search(r'widata|industry|sector|catalog|directory|metadata|listing|master|nganh',rel,re.I):continue
            try:
                with path.open(encoding='utf-8-sig',newline='') as f: headers=next(csv.reader(f),[])
                hints.append({'path':rel,'columns':headers[:80]})
            except (OSError,UnicodeError,csv.Error):continue
            if len(hints)>=80:break
        Path(sys.argv[1]).write_text(json.dumps({'summary':r,'source_header_inventory':hints,'unclassified':[{'symbol':x['symbol'],'parent':x['parent'],'source_labels':x['source_labels'],'classification':x['classification'],'exchange':x['exchange'],'price_asof':x['price_asof']} for x in u['rows'] if x['parent'] in (UNKNOWN,UNMAPPED)],'classified_rows':[{'symbol':x['symbol'],'parent':x['parent'],'child':x['child'],'classification':x['classification'],'has_dated_sector_evidence':x['has_dated_sector_evidence'],'sources':x['sources'],'source_dates':x['source_dates'],'exchange':x['exchange'],'exchange_snapshot_hint':x['exchange_snapshot_hint']} for x in u['rows'] if x['parent'] not in (UNKNOWN,UNMAPPED)],'excluded':u['excluded']},ensure_ascii=False,indent=2),encoding='utf-8')
    if not r['classified']:raise SystemExit('STOP: no usable classification in actual local sources')
