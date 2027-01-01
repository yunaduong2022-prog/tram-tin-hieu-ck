"""Catch-up coordinator. No historic live backfill, no publication bypass."""
import argparse
import os
from contextlib import contextmanager
from datetime import datetime, time, timedelta
from pathlib import Path
import morning_note_twostage_v1j2 as v


def target(now):
    now=v.at(now)
    return now.date()+timedelta(days=now.time()>=time(21))


@contextmanager
def local_lock(root):
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    with (root/'catchup.lock').open('a+b') as f:
        f.seek(0,2)
        if f.tell()==0:f.write(b'0');f.flush()
        f.seek(0)
        if os.name=='nt':
            import msvcrt
            try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            except OSError:yield False;return
        else:
            import fcntl
            try:fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:yield False;return
        try:yield True
        finally:
            f.seek(0)
            if os.name=='nt':msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
            else:fcntl.flock(f.fileno(),fcntl.LOCK_UN)


def run(store,archive,*,now_fn=lambda:datetime.now(v.VN),collector=v.collect,export_dir=None,manual_retry=False):
    now=v.at(now_fn());day=target(now);archive=Path(archive)
    def result(status):return {'issue':str(day),'status':status}
    phase='evening' if now.time()<v.morning_time(day) or now.time()>=time(21) else 'morning'
    if not v.schedule_check(phase,day,now,catchup=True):return result('SKIP: non-trading day')
    if (archive/f'{day}.json').exists():return result('SKIP: existing archive (immutable)')
    evening=store.get(day,'evening');morning=store.get(day,'morning')
    def collect_once(stage):
        # Durable bounded attempts, including crashed processes. No retry storm on UI reruns.
        attempts=[store.get(day,f'{stage}-attempt-{i}') for i in range(1,4)]
        used=[x for x in attempts if x is not None]
        stamp=v.at(now_fn())
        prefix=f'{stage}-attempt-'
        if manual_retry:
            if stage!='morning':return 'BLOCKED: manual retry only after morning cutoff'
            prefix=f'{stage}-manual-attempt-'
            used=[x for i in range(1,4) if (x:=store.get(day,prefix+str(i))) is not None]
        if len(used)>=3:return 'BLOCKED: retry limit; review required'
        if not manual_retry and used and stamp-v.at(used[-1]['started_at'])<timedelta(minutes=30):
            last=store.get(day,prefix+str(len(used))+'-result') or {}
            return 'WAIT: retry cooldown'+(' · '+last['reason'] if last.get('reason') else '')
        key=prefix+str(len(used)+1)
        store.put(day,key,{'started_at':stamp.isoformat()})
        try:
            status=v.execute(stage,day,store,archive,now_fn=now_fn,collector=collector,catchup=True)
        except Exception as exc:
            # Log the failing step and exception class, not credentials or raw response bodies.
            import traceback
            trace=traceback.extract_tb(exc.__traceback__)
            detail=[{'file':Path(f.filename).name,'line':f.lineno,'function':f.name} for f in trace[-5:]]
            reason=str(exc)[:220] if isinstance(exc,(UnboundLocalError,NameError)) or str(exc).startswith('International close missing:') else type(exc).__name__
            store.put(day,key+'-result',{'finished_at':v.at(now_fn()).isoformat(),'status':'error','type':type(exc).__name__,'reason':reason,'frames':detail})
            if day<v.CHANGE_DAY:raise
            return 'BLOCKED: '+stage+' · '+reason
        store.put(day,key+'-result',{'finished_at':v.at(now_fn()).isoformat(),'status':status})
        return status
    if phase=='evening':
        if evening is not None:v.validate_stage(evening,'evening',day);return result('SKIP: evening exists')
        return result(collect_once('evening'))
    if morning is None:
        status=collect_once('morning')
        if status!='MORNING SAVED':return result(status)
    else:v.validate_stage(morning,'morning',day,evening['sha256'] if evening else None)
    now=v.at(now_fn())
    if target(now)!=day:return result('WAIT: collection crossed issue boundary')
    if now.time()<v.final_time(day):return result('MORNING SAVED; final not due')
    if os.environ.get('MIN_MN_AUTO_PUBLISH_ENABLED')!='true' or os.environ.get('MIN_MN_DISTRIBUTION_CONFIRMED')!='true':return result('DRAFT READY; publication disabled')
    return result(v.execute('final',day,store,archive,now_fn=now_fn,collector=collector,export_dir=export_dir,catchup=True))


def local_run(root,archive,**kwargs):
    with local_lock(root) as locked:
        if not locked:return {'status':'SKIP: another local run active'}
        from morning_note_sync_v1j4 import smart_run
        return smart_run(v.Store(local=root),archive,**kwargs)


def preview(root,day,now):
    """Private preview, never masquerades as an archived final."""
    from morning_note_sync_v1j4 import RevisionStore
    store=RevisionStore(v.Store(local=root));e=store.get(day,'evening');m=store.get(day,'morning')
    if not (m or e):return None
    doc=m or e
    payload=v.validate_stage(doc,doc['stage'],day,e['sha256'] if m and e else None)
    if v.at(doc['observed_at'])>v.at(now):return None
    return payload, v.at(doc['observed_at']), doc['stage']


def main():
    p=argparse.ArgumentParser();p.add_argument('--local-store',type=Path);p.add_argument('--archive',type=Path);p.add_argument('--retry-morning',action='store_true');a=p.parse_args()
    import morning_note_v1 as m
    public=m.ROOT/'data'/'min_morning_note'
    if a.local_store:
        if not a.archive or a.archive.resolve()==public.resolve():p.error('Local mode requires separate private archive')
        result=local_run(a.local_store,a.archive,manual_retry=a.retry_morning)
    else:
        if a.archive or a.retry_morning:p.error('--archive and --retry-morning require --local-store')
        from morning_note_sync_v1j4 import smart_run
        result=smart_run(v.r2_store(),public,export_dir=os.environ.get('MIN_MN_EXPORT_DIR'))
    import json
    print(json.dumps(result,ensure_ascii=False))
    if result['status'].startswith('BLOCKED'):raise SystemExit(2)

if __name__=='__main__':main()
