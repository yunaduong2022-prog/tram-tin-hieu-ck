"""Smart draft revisions using the shared EOD warehouse; never update code or final archives."""
from copy import deepcopy
from datetime import datetime, time
from pathlib import Path
import os
import re
import subprocess
import tempfile
import morning_note_twostage_v1j2 as v

CODES=('VNINDEX','VN30')
MAX_REVISIONS=8


def index_snapshot(root,day):
    import morning_note_v1 as m
    import pandas as pd
    root=Path(root); expected=v.expected_vn(day)
    raw=None
    frame=m.load_index_frame(None,root=root)
    quotes,session=m.indices(frame,day)
    if session!=expected or any(quotes.get(k,{}).get('day')!=str(expected) or quotes[k].get('change') is None for k in CODES):
        try:raw=pd.read_csv(root/'eod_prices.csv',encoding='utf-8-sig',usecols=['Mã','Ngày','Giá đóng cửa'])
        except (OSError,ValueError):raw=None
        frame=m.load_index_frame(None,raw=raw,root=root)
        quotes,session=m.indices(frame,day)
    # Require previous actual session, not a return across a missing trading day.
    prev=v.expected_vn(expected)
    if session!=expected or any(quotes.get(k,{}).get('day')!=str(expected) or quotes[k].get('change') is None for k in CODES):return {},None
    previous,_=m.indices(frame,expected)
    if any(previous.get(k,{}).get('day')!=str(prev) for k in CODES):return {},None
    return quotes,session


def domestic(root,day,*,allow_fetch=False):
    import morning_note_v1 as m
    from morning_note_v1i import with_foreign,with_liquidity
    root=Path(root);quotes,session=index_snapshot(root,day)
    if session is None:return dict(session=None,quotes={},facts=[])
    close=quotes['VNINDEX']['price']
    facts=with_foreign(with_liquidity(m.market(session,close,root),session,close,allow_fetch=allow_fetch),session,root,allow_fetch=allow_fetch,close=close)
    verified=v.load_verified_facts(root,session,close)
    if verified:
        replace=set(v.REQUIRED[1:4])|{'Tỷ trọng thỏa thuận','Khớp lệnh so phiên trước','Khớp lệnh so TB20','Đối chiếu tổng GTGD'}
        facts=[f for f in facts if f[0] not in replace]+verified
    return dict(session=str(session),quotes=quotes,facts=[list(f) for f in facts])


def _git(repo,*args,timeout=45):
    return subprocess.run(['git','-C',str(repo),*args],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,env={**os.environ,'GIT_TERMINAL_PROMPT':'0'}).stdout


def main_snapshot(root,day,*,allow_fetch=False):
    """Read only named data files from origin/main into a temporary directory.
    No checkout, merge, reset, or overwrite of the user's current branch/data.
    A missing upstream session is not a license to substitute older data.
    """
    root=Path(root); repo=root.parent; session=v.expected_vn(day)
    _git(repo,'fetch','--no-tags','origin','refs/heads/main',timeout=75)
    commit=_git(repo,'rev-parse','FETCH_HEAD').decode().strip()
    if not re.fullmatch(r'[0-9a-f]{40,64}',commit):raise ValueError('Invalid Git commit')
    files=['index_prices.csv']+[f'{folder}/{session}.json' for folder in ('hose_breadth_daily','hose_proprietary_daily','cafef_market_daily','min_hose_liquidity_v1h3','min_morning_note/verified_eod_v1j2','min_morning_note/foreign_reference_v1i1')]
    with tempfile.TemporaryDirectory(prefix='min-mn-sync-') as td:
        dst=Path(td)
        for name in files:
            p=dst/name;p.parent.mkdir(parents=True,exist_ok=True)
            try:raw=_git(repo,'show',commit+':data/'+name)
            except subprocess.CalledProcessError:continue
            if len(raw)>20_000_000:raise ValueError('Shared data file exceeds limit')
            p.write_bytes(raw)
        # The main index file is authoritative for this snapshot; do not blend
        # index closes from another source/date when upstream has not arrived.
        out=domestic(dst,day,allow_fetch=allow_fetch)
        out['sync_commit']=commit
        return out


def market_part(payload):
    return dict(session=payload.get('session'),quotes={k:deepcopy(payload.get('quotes',{}).get(k)) for k in CODES if payload.get('quotes',{}).get(k)},facts=deepcopy(payload.get('facts',[])))


def choose(old,new,day):
    """No degradation of already verified same-session facts; no stale fallback."""
    expected=str(v.expected_vn(day))
    def exact(p):return p.get('session')==expected and all(p.get('quotes',{}).get(k,{}).get('day')==expected for k in CODES)
    if not exact(new):return old if exact(old) else dict(session=None,quotes={},facts=[])
    if not exact(old):return new
    from morning_note_recovery_v1j5 import merge
    return merge(old,new,day)


def apply_domestic(payload,new):
    p=deepcopy(payload);p['session']=new['session'];p['facts']=deepcopy(new['facts'])
    p['quotes']={k:x for k,x in p.get('quotes',{}).items() if k not in CODES};p['quotes'].update(deepcopy(new['quotes']))
    return p


class RevisionStore:
    """Immutable stage revisions; existing final and attempt keys unchanged."""
    def __init__(self,base):self.base=base
    def get(self,day,stage):
        doc=self.base.get(day,stage)
        if stage not in ('evening','morning') or doc is None:return doc
        for i in range(1,MAX_REVISIONS+1):
            nxt=self.base.get(day,f'{stage}-revision-{i}')
            if nxt is None:break
            if nxt.get('supersedes')!=doc.get('sha256') or nxt.get('sha256')!=v.digest({k:x for k,x in nxt.items() if k!='sha256'}):raise ValueError('Invalid draft revision chain')
            doc=nxt
        return doc
    def put(self,day,stage,doc):self.base.put(day,stage,doc)
    def revise(self,day,stage,doc):
        prior=self.get(day,stage)
        if prior is None or self.base.get(day,'final') is not None:raise ValueError('Cannot revise missing/finalized stage')
        doc={**doc,'supersedes':prior['sha256']};doc['sha256']=v.digest({k:x for k,x in doc.items() if k!='sha256'})
        for i in range(1,MAX_REVISIONS+1):
            key=f'{stage}-revision-{i}'
            if self.base.get(day,key) is None:self.base.put(day,key,doc);return doc
        raise ValueError('Draft revision limit; review required')


def smart_run(base,archive,*,now_fn=lambda:datetime.now(v.VN),collector=None,root=None,fetch_main=None,export_dir=None,manual_retry=False):
    import morning_note_catchup_v1j3 as c
    import morning_note_v1 as m
    now=v.at(now_fn());day=c.target(now);phase='evening' if now.time()<v.morning_time(day) or now.time()>=time(21) else 'morning'
    store=RevisionStore(base);root=Path(root or m.ROOT/'data');archive=Path(archive)
    if not v.schedule_check(phase,day,now,catchup=True) or (archive/f'{day}.json').exists() or base.get(day,'final') is not None:
        return c.run(store,archive,now_fn=now_fn,collector=collector or v.collect,export_dir=export_dir,manual_retry=manual_retry)
    evening=store.get(day,'evening');morning=store.get(day,'morning')
    current=morning if phase=='morning' else evening
    parent=evening['sha256'] if phase=='morning' and evening else None
    if current:v.validate_stage(current,phase,day,parent)
    local=domestic(root,day,allow_fetch=False)
    selected=choose(market_part((current or evening)['payload']) if (current or evening) else dict(session=None,quotes={},facts=[]),local,day)
    # Upstream reads are rate limited per 30-minute bucket and only when needed.
    sync_status='Kho EOD chung'
    if v.market_errors(selected,day) and (fetch_main if fetch_main is not None else os.environ.get('MIN_MN_SYNC_MAIN')=='true'):
        slot=now.strftime('%Y%m%d%H')+str(now.minute//30);key='sync-'+slot
        if base.get(day,key) is None:
            base.put(day,key,{'started_at':now.isoformat()})
            try:
                upstream=main_snapshot(root,day)
                # Never silently choose between conflicting same-session closes.
                if selected.get('session') and upstream.get('session')==selected['session'] and any(abs(selected['quotes'][k]['price']-upstream['quotes'][k]['price'])>.02 for k in CODES):
                    raise RuntimeError('EOD local/main khác giá đóng cửa; cần đối soát')
                selected=choose(selected,upstream,day);sync_status='Đã kiểm tra origin/main (không đổi branch)'
            except (OSError,ValueError,subprocess.SubprocessError):sync_status='Chưa đồng bộ được origin/main'
    # Missing facts trigger bounded targeted recovery, not another RSS/research run.
    # Stored evidence is private and immutable, separate from the shared data files.
    if day>=v.CHANGE_DAY and selected.get('session') and (not current or v.market_errors(selected,day)) and collector is None:
        from morning_note_recovery_v1j5 import recover
        slot=now.strftime('%Y%m%d%H')+str(now.minute//30); key='recovery-v1j6-'+phase+'-'+slot
        cached=base.get(day,key)
        if cached is None:
            try:
                selected,audit=recover(selected,day)
                base.put(day,key,{'observed_at':v.at(now_fn()).isoformat(),'snapshot':selected,'audit':audit})
                sync_status+=' · phục hồi EOD'
            except Exception as exc:sync_status+=' · phục hồi EOD lỗi: '+type(exc).__name__
        elif isinstance(cached.get('snapshot'),dict):selected=choose(selected,cached['snapshot'],day)
    if current and phase=='morning' and manual_retry and day>=v.CHANGE_DAY and collector is None and getattr(base,'local',None) is not None:
        # Explicit owner refresh of the news at the original morning observation;
        # immutable stage revisions, no second EOD or international quote read.
        from morning_note_news_v1j10 import refresh_payload
        from morning_note_research_v1g import load_codes
        from morning_note_v1i import previous_stories
        from morning_note_watch_v1j8 import selected as selected_watch,watched
        from morning_note_opinion_v1j6 import owner_store
        from morning_note_editions_v1j7 import owner_enabled,edition_dirs
        if not owner_enabled(archive) or edition_dirs(archive,day):return {'issue':str(day),'status':'SKIP: owner draft only / approved edition exists'}
        attempts=[i for i in range(1,4) if base.get(day,f'news-v1j10-attempt-{i}') is None]
        if not attempts:return {'issue':str(day),'status':'BLOCKED: news refresh limit; original draft retained'}
        key=f'news-v1j10-attempt-{attempts[0]}';base.put(day,key,{'started_at':now.isoformat()})
        try:
            stamp=v.at(current['observed_at']);vals=selected_watch(owner_store(archive),day)
            if vals is None:vals=watched(current['payload'].get('groups',{}))
            codes=load_codes(root/'company_directory.csv')|set(vals)
            new=refresh_payload(current['payload'],stamp,vals,codes,archive=archive,previous=previous_stories((root/'min_morning_note',archive),day,stamp),day=day)
            if c.target(v.at(now_fn()))!=day or (archive/f'{day}.json').exists() or edition_dirs(archive,day):raise ValueError('Issue finalized or changed')
            if v.digest(new)!=v.digest(current['payload']):store.revise(day,phase,v.stage_doc(phase,day,stamp,new,parent,catchup=True))
            status='DRAFT NEWS REFRESHED · original observation cutoff retained'
        except Exception as exc:status='BLOCKED: news refresh · '+type(exc).__name__+' · original draft retained'
        base.put(day,key+'-result',{'finished_at':v.at(now_fn()).isoformat(),'status':status})
        return {'issue':str(day),'status':status,'sync':sync_status}
    if current:
        new=apply_domestic(current['payload'],selected)
        from morning_note_editorial_v1j4 import curate
        new['groups']=curate(new.get('groups',{}))
        if v.digest(new)!=v.digest(current['payload']):
            observed=v.at(now_fn())
            if c.target(observed)!=day:return {'issue':str(day),'status':'WAIT: issue boundary'}
            doc=v.stage_doc(phase,day,observed,new,parent,catchup=True)
            store.revise(day,phase,doc)
    def collect_stage(day,stage,old=None,*,now_fn):
        if collector is not None:return collector(day,stage,old,now_fn=now_fn) if stage=='morning' else collector(day,stage,now_fn=now_fn)
        # Live exact-session fact fallback belongs to normal collection only.
        snapshot=selected if not v.market_errors(selected,day) or day>=v.CHANGE_DAY else choose(selected,domestic(root,day,allow_fetch=True),day)
        if old:snapshot=choose(market_part(old),snapshot,day)
        from morning_note_watch_v1j8 import selected as selected_watch_symbols
        from morning_note_opinion_v1j6 import owner_store
        watch_store=base if getattr(base,'s3',None) is not None else owner_store(archive)
        return v.collect(day,stage,old,root=root,now_fn=now_fn,domestic_override=snapshot,watch_symbols=selected_watch_symbols(watch_store,day),previous_roots=(archive,))
    result=c.run(store,archive,now_fn=now_fn,collector=collect_stage,export_dir=export_dir,manual_retry=manual_retry)
    result['sync']=sync_status;result['expected_session']=str(v.expected_vn(day))
    doc=store.get(day,phase)
    if doc:result['market_errors']=v.market_errors(doc['payload'],day)
    if current and doc and doc['sha256']!=current['sha256']:result['status']='DRAFT REFRESHED · '+result['status']
    return result
