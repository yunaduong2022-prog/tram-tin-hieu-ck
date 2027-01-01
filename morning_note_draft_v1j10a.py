"""Explicit owner-only news revision for an existing morning draft; no scheduler or new issue."""
from datetime import date, datetime
from pathlib import Path
import os
import morning_note_twostage_v1j2 as v


def counts(payload):
    from morning_note_watch_v1j8 import watch_rows
    g=payload.get('groups',{})
    return {**{k:len(g.get(k,[])) for k in ('world','macro','company')},'watch':len(watch_rows(g))}


def refresh_existing(stages,archive,day,*,root=None,reviewed_only=False,editorial_only=False,research_only=False,now_fn=lambda:datetime.now(v.VN)):
    from morning_note_catchup_v1j3 import local_lock
    from morning_note_sync_v1j4 import RevisionStore,MAX_REVISIONS
    from morning_note_editions_v1j7 import owner_enabled,edition_dirs
    from morning_note_opinion_v1j6 import owner_store
    from morning_note_watch_v1j8 import selected,watched
    from morning_note_research_v1g import load_codes
    from morning_note_v1i import previous_stories
    from morning_note_news_v1j10 import refresh_payload
    from morning_note_v1 import ROOT
    day=date.fromisoformat(str(day));archive=Path(archive);root=Path(root or ROOT/'data');stages=Path(stages)
    public=root/'min_morning_note';now=v.at(now_fn())
    def blocked(reason,**kw):return dict(ok=False,status=reason,**kw)
    if not owner_enabled(archive) or os.environ.get('MIN_MN_OPINION_R2')=='true':return blocked('Local owner mode required')
    if archive.resolve()==public.resolve() or archive.resolve()==stages.resolve():return blocked('Private archive and stage paths must be separate')
    if not v.CHANGE_DAY<=day<=now.date():return blocked('Not an eligible existing morning issue')
    with local_lock(stages) as locked:
        if not locked:return blocked('Another local update is active')
        base=v.Store(local=stages);store=RevisionStore(base)
        def finalized():return bool((archive/f'{day}.json').exists() or (public/f'{day}.json').exists() or edition_dirs(archive,day) or base.get(day,'final') is not None)
        if finalized():return blocked('An archived/approved edition already exists; unchanged')
        current=store.get(day,'morning');evening=store.get(day,'evening')
        if current is None:return blocked('No existing morning draft; no reconstruction')
        parent=evening['sha256'] if evening else None
        old=v.validate_stage(current,'morning',day,parent);cutoff=v.at(current['observed_at'])
        if cutoff>now:return blocked('Existing observation is in the future')
        before=counts(old)
        if base.get(day,f'morning-revision-{MAX_REVISIONS}') is not None:return blocked('Draft revision limit reached',before=before)
        version='v1j10i' if research_only else 'v1j10g' if editorial_only else 'v1j10d'
        attempt=next((i for i in range(1,4) if base.get(day,f'news-{version}-attempt-{i}') is None),None)
        if attempt is None:return blocked('News refresh limit reached',before=before)
        key=f'news-{version}-attempt-{attempt}'
        base.put(day,key,{'started_at':now.isoformat(),'issue':str(day),'cutoff':cutoff.isoformat(),'mode':'research-only' if research_only else 'editorial-only' if editorial_only else 'reviewed-only' if reviewed_only else 'selected-draft'})
        try:
            vals=selected(owner_store(archive),day)
            if vals is None:vals=watched(old.get('groups',{}))
            codes=load_codes(root/'company_directory.csv')|set(vals)
            if research_only:
                from morning_note_research_v1j10i import repair_selected
                groups,detail=repair_selected(old.get('groups',{}),cutoff,day)
                audit={'source':'News Intelligence V1J10B',**detail}
                if groups==old.get('groups',{}):
                    result=dict(ok=True,status='RESEARCH ALREADY CURRENT',before=before,after=before,audit=audit)
                    base.put(day,key+'-result',{'finished_at':v.at(now_fn()).isoformat(),**result})
                    return result
                new={**old,'groups':groups,'research_health':[audit]+list(old.get('research_health',[]))}
            elif editorial_only:
                from morning_note_quality_v1j10g import repair_selected
                groups,detail=repair_selected(old.get('groups',{}),cutoff,day)
                if groups==old.get('groups',{}):
                    result=dict(ok=True,status='EDITORIAL ALREADY CURRENT',before=before,after=before,audit=detail)
                    base.put(day,key+'-result',{'finished_at':v.at(now_fn()).isoformat(),**result})
                    return result
                audit={'source':'News Intelligence V1J10B','engine_version':'V1J10G','state':'editorially_reviewed',**detail}
                new={**old,'groups':groups,'research_health':[audit]+list(old.get('research_health',[]))}
            elif reviewed_only:
                from morning_note_watch_v1j10d import fill_reviewed_watch
                from morning_note_watch_v1j8 import same
                groups,reviewed=fill_reviewed_watch(old.get('groups',{}),vals,cutoff,day,same=same)
                if not reviewed:raise ValueError('No missing eligible reviewed watch card')
                audit={'source':'News Intelligence V1J10B','engine_version':'V1J10D','state':'editorially_reviewed','watch_verified':[],'watch_editorially_reviewed':reviewed,'watch_final_count':sum(bool(x.get('story')) for x in groups.get('watch',[]))}
                new={**old,'groups':groups,'research_health':[audit]+list(old.get('research_health',[]))}
            else:
                new=refresh_payload(old,cutoff,vals,codes,archive=archive,previous=previous_stories((public,archive),day,cutoff),day=day)
            allowed={'groups','rss_ok','rss_total','rss_errors','research','research_health','news_refresh'}
            if {k:x for k,x in new.items() if k not in allowed}!={k:x for k,x in old.items() if k not in allowed}:raise ValueError('Non-news fields changed')
            after=counts(new)
            if research_only:
                if any(new['groups'].get(k)!=old['groups'].get(k) for k in ('world','macro','watch')):raise ValueError('Non-target cards changed')
            elif editorial_only:
                if after['watch']!=before['watch'] or after['company']!=before['company'] or sum(after.values())<sum(before.values()):raise ValueError('Editorial coverage decreased')
                if new['groups'].get('watch')!=old['groups'].get('watch') or new['groups'].get('company')!=old['groups'].get('company'):raise ValueError('Non-target cards changed')
            elif any(after[k]<before[k] for k in before):raise ValueError('Coverage decreased')
            if finalized() or store.get(day,'morning')['sha256']!=current['sha256']:raise ValueError('Draft changed or finalized during collection')
            finished=v.at(now_fn());audit=next((x for x in new.get('research_health',[]) if x.get('source') in ('News Intelligence V1J10','News Intelligence V1J10B')),{})
            new={**new,'news_refresh':{'refreshed_at':finished.isoformat(),'cutoff':cutoff.isoformat(),'before':before,'after':after}}
            store.revise(day,'morning',v.stage_doc('morning',day,cutoff,new,parent,catchup=True))
            result=dict(ok=True,status='DRAFT NEWS REFRESHED',before=before,after=after,cutoff=cutoff.isoformat(),refreshed_at=finished.isoformat(),audit=audit)
        except Exception as exc:
            result=blocked('News refresh blocked: '+type(exc).__name__,before=before)
        base.put(day,key+'-result',{'finished_at':v.at(now_fn()).isoformat(),**result})
        return result


def main():
    import argparse,json
    parser=argparse.ArgumentParser(description='Refresh news for one existing private morning draft')
    parser.add_argument('--issue',required=True,type=date.fromisoformat)
    parser.add_argument('--local-store',required=True,type=Path)
    parser.add_argument('--archive',required=True,type=Path)
    parser.add_argument('--reviewed-only',action='store_true',help='Fill missing reviewed cards for 2026-12-31 without live search')
    parser.add_argument('--editorial-only',action='store_true',help='Apply reviewed corrections to existing 2026-12-31 draft only')
    parser.add_argument('--research-only',action='store_true',help='Apply reviewed investment company candidates for 31/12 only')
    args=parser.parse_args()
    if sum((args.editorial_only,args.reviewed_only,args.research_only))>1:parser.error('Choose one review mode')
    result=refresh_existing(args.local_store,args.archive,args.issue,reviewed_only=args.reviewed_only,editorial_only=args.editorial_only,research_only=args.research_only)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if not result['ok']:raise SystemExit(2)


if __name__=='__main__':main()
