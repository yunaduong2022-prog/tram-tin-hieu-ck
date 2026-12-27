"""Current catalog observations, separate from EOD and legacy scoring. No implicit publish."""
import argparse, collections, datetime as dt, json, os, tempfile
from pathlib import Path
import sector_public_http_v33181b2 as H
import sector_universe_v33181 as U
import sector_icb_mapping_v33181b25 as B25
FOLDER='min_security_master_daily'
VERSION='V33181B2'
BOARDS=('HOSE','HNX','UPCOM')
KBS='https://kbbuddywts.kbsec.com.vn/iis-server/investment/stock/search/data'
BASE_SOURCES=['SSI_iBoard','Vietcap_catalog','Vietcap_ICB']

# Guard against truncated responses, not a stock liquidity/capitalization filter.
MIN_REFERENCE=1000
MIN_ICB_COVERAGE=.95
MIN_PREVIOUS_RATIO=.95
TECH='FPT CMG ELC VGI FOX CTR VNZ FOC VEC SGT VTP'.split()
# Exact provider label aliases only; never infer from ticker/name or a numerical code prefix.
EXTRA={}
for parent,child,labels in [
 ('Công nghệ – Viễn thông',U.NO_CHILD,'Technology|Công nghệ'),
 ('Công nghệ – Viễn thông','Công nghệ thông tin','Công nghệ thông tin|Software and Computer Services|Phần mềm và dịch vụ máy tính|Phần mềm & dịch vụ máy tính'),
 ('Công nghệ – Viễn thông','Viễn thông & hạ tầng viễn thông','Telecommunications|Viễn thông|Fixed Line Telecommunications|Mobile Telecommunications|Viễn thông cố định|Viễn thông di động|Telecommunications Service Providers|Dịch vụ viễn thông'),
 ('Công nghệ – Viễn thông','Điện tử & hạ tầng công nghệ','Technology Hardware and Equipment|Thiết bị và phần cứng công nghệ|Thiết bị và phần cứng máy tính|Phần cứng và thiết bị công nghệ'),
 ('Ngân hàng',U.NO_CHILD,'Banks|Ngân hàng'),('Bảo hiểm',U.NO_CHILD,'Insurance|Bảo hiểm'),
 ('Chứng khoán',U.NO_CHILD,'Investment Services|Môi giới chứng khoán|Dịch vụ chứng khoán'),
 ('Thép',U.NO_CHILD,'Iron and Steel|Sắt thép|Thép'),('Vật liệu xây dựng','Xi măng','Cement|Xi măng'),
 ('Bất động sản',U.NO_CHILD,'Real Estate|Bất động sản'),('Hóa chất','Phân bón','Fertilizers|Phân bón'),
 ('Vận tải – Logistics','Bưu chính & logistics','Delivery Services|Chuyển phát nhanh|Dịch vụ bưu chính')]:
    for label in labels.split('|'):EXTRA[U.norm(label)]=(parent,child)

def legacy_mapping(levels):
    if not levels:return U.UNKNOWN,U.NO_CHILD,'missing_icb'
    matches=[(i,EXTRA.get(U.norm(n),U.TAX.get(U.norm(n)))) for i,c,n in levels]
    matches=[(i,p) for i,p in matches if p and U.norm(p[0]) not in U.THEMES]
    # For broad technology/telecom provider branches, keep one parent, even if deeper
    # labels are not in the MIN dictionary. Other broad ICB industries are not guessed.
    tech=[(i,p) for i,p in matches if p[0]=='Công nghệ – Viễn thông']
    if tech:matches=tech
    if matches:
        i,(p,c)=max(matches,key=lambda x:x[0]);return p,c,'min_label'
    return U.UNMAPPED,U.NO_CHILD,'unmapped_icb'

def mapping(levels, revision=B25.REVISION):
    old = legacy_mapping(levels)
    if revision is None:
        return old
    if revision != B25.REVISION:
        raise ValueError('unknown mapping revision')
    if old[2] == 'unmapped_icb':
        match = B25.lookup(levels)
        if match:
            return (*match, 'min_label')
    return old

def invalid_vci_details(obj):
    out=[]
    for r in H.rows(obj):
        if not isinstance(r,dict) or H.txt(r.get('type')).lower()!='stock':continue
        symbol=H.sym(r.get('symbol') or r.get('code'))
        raw_board=H.txt(r.get('exchange') or r.get('board'))
        if not symbol or not H.board(raw_board):
            explicit_target=any(H.board(r.get(k)) for k in ('exchange','board'))
            # Unknown board is not evidence of any of the three target exchanges.
            # Malformed symbols or explicit target boards are NOT safe to quarantine.
            safe=bool(symbol and not explicit_target)
            out.append(dict(symbol=symbol or None,raw_board=raw_board[:80],safe_to_quarantine=safe))
    return out

def catalog_check(ssi,vci,kbs=None):
    s,sc,_,su=H.listing(ssi,'SSI');v,vc,_,vu=H.listing(vci,'VCI')
    invalid=invalid_vci_details(vci)
    k,kc,_,ku=H.listing(kbs,'KBS')
    detail=dict(ssi_count=len(s),vci_count=len(v),kbs_count=len(k),ssi_invalid=su,vci_invalid=vu,kbs_invalid=ku,
        ssi_conflicts=sc,vci_conflicts=vc,kbs_conflicts=kc,only_ssi=sorted(s.keys()-v.keys()),only_vci=sorted(v.keys()-s.keys()),
        different_board=sorted(x for x in s.keys()&v.keys() if s[x]!=v[x]),vci_invalid_details=invalid,
        vci_invalid_board_counts=dict(collections.Counter(r['raw_board'] or '(empty)' for r in invalid)),
        three_way_exact=bool(s) and s==v==k,quarantined_vci_rows=0)
    if sc or vc or su or not s or s!=v:detail['stop']='CATALOG_CONFLICT_OR_INCOMPLETE'
    elif vu:
        if len(invalid)!=vu or any(not r['safe_to_quarantine'] for r in invalid):detail['stop']='VCI_INVALID_TARGET_OR_SYMBOL'
        elif not detail['three_way_exact'] or kc or ku:detail['stop']='KBS_CONFIRMATION_REQUIRED'
        else:detail['quarantined_vci_rows']=vu
    return s,detail

def icb_check(icb,universe):
    """Only catalog members can block current ICB; preserve conflicting paths for review."""
    found=collections.defaultdict(set)
    for r in H.rows(icb):
        if not isinstance(r,dict):continue
        symbol=H.sym(r.get('code')); lv=[]
        for i in range(1,5):
            a=r.get('icbLv'+str(i))
            if isinstance(a,dict) and H.txt(a.get('code')) and H.txt(a.get('name')):
                lv.append((i,H.txt(a['code']),H.txt(a['name'])))
        if symbol and lv:found[symbol].add(tuple(lv))
    members={}; conflicts={}; outside=[]; compatible=[]
    for symbol,paths in sorted(found.items()):
        if symbol not in universe:
            if len(paths)>1:outside.append(symbol)
            continue
        if len(paths)==1:members[symbol]=next(iter(paths));continue
        # Only accept one explicitly supplied path containing every other path.
        # Do not synthesize a path, choose by row order or discard inconsistent labels.
        supersets=[p for p in paths if all(set(q)<=set(p) for q in paths)]
        if len(supersets)==1:
            members[symbol]=supersets[0];compatible.append(symbol)
        else:conflicts[symbol]=[list(map(list,p)) for p in sorted(paths)]
    audit=dict(active_conflict_count=len(conflicts),active_conflicts=conflicts,
        outside_catalog_conflict_count=len(outside),outside_catalog_conflicts=outside,
        compatible_partial_count=len(compatible),compatible_partial_symbols=compatible,
        resolved_active_count=len(members),missing_active_count=len(set(universe)-set(members)-set(conflicts)))
    return members,audit

def collect(ssi,vci,icb,observed_at,kbs=None,allow_icb_conflicts=False):
    s,audit=catalog_check(ssi,vci,kbs)
    if audit.get('stop'):raise ValueError(audit['stop'])
    if len(s)<MIN_REFERENCE:raise ValueError('CATALOG_TOO_SMALL')
    if any(U.symbol(x)!=x for x in s):raise ValueError('UNSUPPORTED_EQUITY_SYMBOL_SCHEMA')
    if not {'HOSE','UPCOM'}<=set(s.values()):raise ValueError('CATALOG_MISSING_BOARD')
    members,icb_audit=icb_check(icb,s)
    conflicts=icb_audit['active_conflicts']
    if conflicts and not allow_icb_conflicts:raise ValueError('ICB_CONFLICTING_ACTIVE_ROWS')
    if len(set(members)&set(s))/len(s)<MIN_ICB_COVERAGE:raise ValueError('ICB_COVERAGE_BELOW_GATE')
    stamp=dt.datetime.fromisoformat(observed_at)
    if stamp.utcoffset()!=dt.timedelta(hours=7):raise ValueError('ICT observation required')
    rows=[]
    for sym,b in sorted(s.items()):
        lv=members.get(sym,()); p,c,state=mapping(lv)
        if sym in conflicts:state='icb_conflict'
        rows.append(dict(symbol=sym,exchange=b,security_type='stock',listing_status='unknown',parent=p,child=c,mapping=state,icb=[list(x) for x in lv]))
    return dict(version=VERSION,mapping_revision=B25.REVISION,observed_at=observed_at,observed_date=stamp.date().isoformat(),sources=BASE_SOURCES+(['KBS_catalog'] if audit['quarantined_vci_rows'] else []),catalog_audit={'quarantined_vci_rows':audit['quarantined_vci_rows'],'three_way_exact':audit['three_way_exact']},icb_conflict_symbols=sorted(conflicts),rows=rows)

def validate(doc):
    if doc.get('version')!=VERSION or doc.get('sources') not in (BASE_SOURCES,BASE_SOURCES+['KBS_catalog']):raise ValueError('invalid catalog source')
    revision=doc.get('mapping_revision')
    if revision not in (None,B25.REVISION):raise ValueError('unknown mapping revision')
    audit=doc.get('catalog_audit',{})
    q=audit.get('quarantined_vci_rows',0)
    if type(q) is not int or q<0 or (q>0)!=(doc['sources']==BASE_SOURCES+['KBS_catalog']) or (q and audit.get('three_way_exact') is not True):raise ValueError('invalid catalog quarantine audit')
    stamp=dt.datetime.fromisoformat(doc['observed_at'])
    if stamp.utcoffset()!=dt.timedelta(hours=7) or stamp.date().isoformat()!=doc['observed_date']:raise ValueError('invalid observation date')
    conflict_symbols=doc.get('icb_conflict_symbols',[])
    if not isinstance(conflict_symbols,list) or any(not isinstance(x,str) or U.symbol(x)!=x for x in conflict_symbols) or conflict_symbols!=sorted(set(conflict_symbols)):raise ValueError('invalid ICB conflict audit')
    conflict_symbols=set(conflict_symbols)
    seen=set(); rows=doc['rows']
    if len(rows)<MIN_REFERENCE:raise ValueError('invalid catalog size')
    for r in rows:
        s=r['symbol'];lv=r['icb']
        if U.symbol(s)!=s or s in seen or r['exchange'] not in BOARDS or r['security_type']!='stock' or r['listing_status']!='unknown':raise ValueError('invalid catalog row')
        if not isinstance(lv,list) or any(not isinstance(x,list) or len(x)!=3 or type(x[0]) is not int or not 1<=x[0]<=4 or not all(isinstance(t,str) and t.strip() for t in x[1:]) for x in lv):raise ValueError('invalid ICB path')
        if [x[0] for x in lv]!=sorted(set(x[0] for x in lv)):raise ValueError('duplicate or unordered ICB levels')
        expected=mapping(lv,revision)
        if s in conflict_symbols:
            if lv:raise ValueError('conflicting ICB path must be empty')
            expected=(U.UNKNOWN,U.NO_CHILD,'icb_conflict')
        if expected!=(r['parent'],r['child'],r['mapping']):raise ValueError('invalid mapping')
        seen.add(s)
    if not conflict_symbols<=seen:raise ValueError('unknown ICB conflict symbol')
    if not {'HOSE','UPCOM'}<={r['exchange'] for r in rows} or sum(bool(r['icb']) for r in rows)/len(rows)<MIN_ICB_COVERAGE:raise ValueError('invalid coverage')
    return doc

def latest(root,asof):
    limit=U.day(asof)
    if not limit:raise ValueError('invalid asof')
    paths=[p for p in (Path(root)/FOLDER).glob('*.json') if (d:=U.day(p.stem)) and d<=limit and p.stem==d.isoformat()]
    if not paths:return None
    p=max(paths,key=lambda p:p.stem);doc=validate(json.loads(p.read_text(encoding='utf-8')))
    if p.stem!=doc['observed_date']:raise ValueError('catalog filename date mismatch')
    return doc

def summary(doc,previous=None):
    rows=doc['rows']; d={r['symbol']:r for r in rows};old={r['symbol']:r for r in previous['rows']} if previous else {}
    return {'observed_date':doc['observed_date'],'mapping_revision':doc.get('mapping_revision'),'total':len(rows),'boards':dict(collections.Counter(r['exchange'] for r in rows)),'icb_matched':sum(bool(r['icb']) for r in rows),'min_mapped':sum(r['mapping']=='min_label' for r in rows),'child_mapped':sum(r['child']!=U.NO_CHILD for r in rows),'mapping_states':dict(collections.Counter(r['mapping'] for r in rows)),'parents':dict(collections.Counter(r['parent'] for r in rows)),'missing_icb':[r['symbol'] for r in rows if not r['icb'] and r['mapping']!='icb_conflict'],'icb_conflict_symbols':doc.get('icb_conflict_symbols',[]),'unmapped_paths':[{'path':json.loads(k),'count':n} for k,n in collections.Counter(json.dumps(r['icb'],ensure_ascii=False) for r in rows if r['mapping']=='unmapped_icb').most_common()],'tech_sample':{s:{k:d[s][k] for k in ('exchange','parent','child','mapping','icb')} for s in TECH if s in d},'new_observations':len(set(d)-set(old)) if previous else None,'absent_since_previous':len(set(old)-set(d)) if previous else None,'board_changes':sum(d[s]['exchange']!=old[s]['exchange'] for s in d.keys()&old.keys()) if previous else None}

def publish(root,doc,approved=False,kbs_approved=False):
    if approved is not True:raise ValueError('PUBLICATION_NOT_APPROVED')
    validate(doc)
    if doc.get('icb_conflict_symbols'):raise ValueError('ICB_CONFLICT_PUBLICATION_BLOCKED')
    if 'KBS_catalog' in doc['sources'] and kbs_approved is not True:raise ValueError('KBS_REUSE_NOT_APPROVED')
    root=Path(root);previous=latest(root,doc['observed_date'])
    folder=root/FOLDER;path=folder/(doc['observed_date']+'.json')
    if path.exists():
        if previous and previous['rows']==doc['rows']:return None
        raise ValueError('SAME_DAY_DIFFERENT_SNAPSHOT_NO_OVERWRITE')
    if previous:
        old={r['symbol'] for r in previous['rows']};new={r['symbol'] for r in doc['rows']}
        if len(old&new)<MIN_PREVIOUS_RATIO*len(old):raise ValueError('CATALOG_SHRINK_GUARD')
    if any(p.stem>doc['observed_date'] for p in folder.glob('*.json')):raise ValueError('NEWER_SNAPSHOT_EXISTS')
    folder.mkdir(parents=True,exist_ok=True)
    # Exclusive create: no existing snapshot can be overwritten. Atomic link from same folder.
    fd,tmp=tempfile.mkstemp(dir=folder,prefix='.staged-')
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:json.dump(doc,f,ensure_ascii=False,separators=(',',':'));f.write('\n')
        os.link(tmp,path)
    finally:os.unlink(tmp)
    return path

def source_status(events):
    # Safe public aggregate only; no provider response bodies or symbol rows.
    fields=('name','attempt','status','http_status','error_type','reason_type')
    return [{**{k:e[k] for k in fields if k in e}, **({'root_type':e['schema']['root_type'],'row_count':e['schema']['row_count']} if 'schema' in e else {})} for e in events]

def last_good_status(root,observed_at):
    day=dt.datetime.fromisoformat(observed_at).date()
    out=dict(status='NO_APPROVED_SNAPSHOT',used_as_live=False,published=False,observed_date=None,age_days=None)
    try:
        old=latest(root,day)
        if old:
            if old.get('icb_conflict_symbols'): raise ValueError('conflicted historical snapshot')
            date=dt.date.fromisoformat(old['observed_date'])
            out.update(status='RETAINED_NOT_USED',observed_date=old['observed_date'],age_days=(day-date).days)
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        out['status']='INVALID_HISTORICAL_SNAPSHOT'
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',default='data');p.add_argument('--report',required=True);p.add_argument('--private-snapshot');p.add_argument('--publish',action='store_true');p.add_argument('--audit-dir',help='Local-only detailed mapping audit');a=p.parse_args(); q=H.Probe(); report=Path(a.report)
    if a.publish and a.audit_dir:raise SystemExit('STOP: audit is probe-only')
    if a.publish and os.environ.get('MIN_PUBLIC_CATALOG_APPROVED')!='true':raise SystemExit('STOP: publication rights not approved')
    audit={};icb_audit={}
    try:
        s=q.get('SSI_catalog',H.SSI);v=q.get('VCI_catalog',H.VCI_LIST);i=q.get('VCI_ICB',H.VCI)
        k=q.get('KBS_catalog',KBS) if H.listing(v,'VCI')[3] else None
        catalog,audit=catalog_check(s,v,k)
        print('V33181B22_CATALOG_CHECK',json.dumps({x:audit[x] for x in ('ssi_count','vci_count','kbs_count','vci_invalid','three_way_exact','quarantined_vci_rows','vci_invalid_board_counts')},ensure_ascii=True),flush=True)
        _,icb_audit=icb_check(i,catalog)
        print('V33181B23_ICB_CHECK',json.dumps({x:icb_audit[x] for x in ('active_conflict_count','outside_catalog_conflict_count','compatible_partial_count','resolved_active_count','missing_active_count')},ensure_ascii=True),flush=True)
        doc=validate(collect(s,v,i,H.now(),k,allow_icb_conflicts=not a.publish));old=latest(a.root,doc['observed_date']);r=summary(doc,old);r['http_checks']=q.events;r['catalog_diagnostic']=audit;r['icb_diagnostic']=icb_audit;r['published']=False
        r['publication_blocked_by_icb']=bool(doc['icb_conflict_symbols'])
        if r['publication_blocked_by_icb']:print('ICB_ACTIVE_CONFLICTS_QUARANTINED_LOCAL_ONLY',len(doc['icb_conflict_symbols']),flush=True)
        if a.audit_dir:
            from sector_mapping_audit_v33181b24 import write_audit
            r['mapping_audit_v33181b24']=write_audit(a.audit_dir,doc,r)
            print('V33181B25_COVERAGE',json.dumps(r['mapping_audit_v33181b24'],ensure_ascii=True),flush=True)
            from sector_readiness_v33181b26 import readiness
            r['publication_readiness_v33181b26']=readiness(doc,r,a.root,a.audit_dir)
            print('V33181B26_READINESS',json.dumps(r['publication_readiness_v33181b26'],ensure_ascii=True),flush=True)
            from sector_subindustry_v33181b27 import subindustry_audit
            r['subindustry_v33181b27']=subindustry_audit(doc,a.audit_dir)
            print('V33181B27_SUBINDUSTRY',json.dumps(r['subindustry_v33181b27'],ensure_ascii=True),flush=True)
        if a.private_snapshot:Path(a.private_snapshot).write_text(json.dumps(doc,ensure_ascii=False),encoding='utf-8')
        if a.publish:
            path=publish(a.root,doc,approved=True,kbs_approved=os.environ.get('MIN_PUBLIC_KBS_CATALOG_APPROVED')=='true');r['published']=bool(path);r['path']=str(path) if path else ''
        print('V33181B27_SOURCE_STATUS',json.dumps(source_status(q.events),ensure_ascii=True),flush=True)
        report.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
        print('V33181B2_ACTUAL_COVERAGE',json.dumps({k:r[k] for k in ('observed_date','total','boards','icb_matched','min_mapped','child_mapped','mapping_states')},ensure_ascii=True));print('DYNAMIC_SECTOR_V33181B2_PROBE_SUCCESS')
    except Exception as e:
        # No fallback substitution: a previous approved snapshot remains untouched.
        fallback=last_good_status(a.root,H.now())
        print('V33181B27_SOURCE_STATUS',json.dumps(source_status(q.events),ensure_ascii=True),flush=True)
        print('V33181B27_LAST_GOOD',json.dumps(fallback,ensure_ascii=True),flush=True)
        report.write_text(json.dumps({'status':'STOP','reason':str(e),'http_checks':q.events,'catalog_diagnostic':audit,'icb_diagnostic':icb_audit,'last_good':fallback},ensure_ascii=False,indent=2),encoding='utf-8');raise SystemExit('STOP: '+str(e))
if __name__=='__main__':main()
