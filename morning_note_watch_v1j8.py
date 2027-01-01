"""Owner watchlist + point-in-time news slots. No fabricated stories or historical writes."""
from datetime import date, timedelta
import re
from copy import deepcopy

DEFAULT_KEY=date(2000,1,1)
MAX_REVISIONS=100
EMPTY='Chưa tìm thấy tin phù hợp trong phạm vi tìm kiếm tối đa 30 ngày.'
WATCH_POLICY_DAY=date(2026,12,31)
WATCH_WINDOWS=(7,15,30)

def extended_watch(cutoff):return cutoff.date()>=WATCH_POLICY_DAY

def watch_meta(row):
    from morning_note_editorial_v1j import stamp
    at=stamp(row.get('published_at'))
    source=str(row.get('source') or '').strip()
    return ' · '.join(x for x in (at.strftime('%d/%m/%Y') if at else '',source,'Đã cập nhật trước đó' if row.get('watch_reused') else '') if x)



def symbols(values,codes=None):
    if not isinstance(values,(list,tuple)):raise ValueError('Danh sách mã không hợp lệ')
    out=[str(v).strip().upper() for v in values if str(v).strip()]
    if len(out) not in (0,3) or len(set(out))!=len(out) or any(not re.fullmatch(r'[A-Z][A-Z0-9]{2,4}',v) for v in out):raise ValueError('Chọn đúng 3 mã khác nhau hoặc bỏ cả 3.')
    if codes is not None and not set(out)<=set(codes):raise ValueError('Mã không có trong danh mục cổ phiếu hiện tại.')
    return out


def slots(groups):
    return [x for x in groups.get('watch',[]) if isinstance(x,dict)]


def watched(groups):return symbols([s['symbol'] for s in slots(groups)])


def watch_rows(groups):return [s['story'] for s in slots(groups) if isinstance(s.get('story'),dict)]


def history(store,day):
    from morning_note_twostage_v1j2 import at,digest
    rows=[]
    for i in range(1,MAX_REVISIONS+1):
        x=store.get(day,f'watch-{i:03}')
        if x is None:break
        if x.get('schema')!=1 or x.get('version')!=i or x.get('parent')!=(rows[-1]['sha256'] if rows else None) or x.get('sha256')!=digest({k:v for k,v in x.items() if k!='sha256'}):raise ValueError('Invalid watch revision')
        symbols(x['symbols']);date.fromisoformat(x['effective']);at(x['updated_at']);rows.append(x)
    return rows


def latest(store,day):
    rows=history(store,day)
    return rows[-1] if rows else None


def save(store,key,values,now,*,expected,effective=None,result=None,asof=None):
    from morning_note_twostage_v1j2 import at,digest
    now=at(now); vals=symbols(values); effective=effective or key
    if effective>now.date()+timedelta(days=1):raise ValueError('Chỉ chọn đến ngày mai')
    prev=latest(store,key);parent=prev['sha256'] if prev else None
    if parent!=expected:raise ValueError('Danh sách đã thay đổi; tải lại trước khi lưu.')
    version=(prev['version'] if prev else 0)+1
    if version>MAX_REVISIONS:raise ValueError('Đạt giới hạn phiên bản theo dõi')
    row=dict(schema=1,version=version,parent=parent,symbols=vals,effective=str(effective),updated_at=now.isoformat())
    if result is not None:row.update(result=result,asof=at(asof).isoformat())
    row['sha256']=digest(row);store.put(key,f'watch-{version:03}',row);return row


def config(store,day):
    if store is None:return None
    own=latest(store,day)
    if own is not None:return own
    defaults=[x for x in history(store,DEFAULT_KEY) if date.fromisoformat(x['effective'])<=day]
    return defaults[-1] if defaults else None


def selected(store,day,codes=None):
    row=config(store,day)
    return symbols(row['symbols'],codes) if row else None


def matches(row,code):
    from morning_note_editor_v1d import company_name_hits
    # A verified issuer tag or exact ticker/name in a headline, not a generic industry guess.
    t=str(row.get('title','')); body=str(row.get('summary',row.get('desc','')))
    if str(row.get('symbol','')).upper()==code:return True
    if code in {'GDP','FDI','USD','VND','FED','VAT','CPI','HOSE','HNX','ETF','DXY','AI','IPO','M&A'}:return False
    from morning_note_v1 import fold
    short_aliases={'PVS':('ptsc','dich vu ky thuat dau khi'), 'HDG':('ha do',), 'GVR':('tap doan cong nghiep cao su','tap doan cao su viet nam')}
    alias_hit=any(re.search(r'(?<!\w)'+re.escape(name)+r'(?!\w)',fold(t)) for name in short_aliases.get(code,()))
    return bool(alias_hit or re.search(r'(?<!\w)'+re.escape(code)+r'(?!\w)',t) or code in company_name_hits(t) or re.search(r'(?i:cổ phiếu|mã chứng khoán|mã|HOSE:|HNX:|UPCoM:)\s*'+re.escape(code)+r'(?!\w)',body))


def candidate_rows(raw,cutoff,values,previous=()):
    from morning_note_v1i import fresh_rows,news_hours
    from morning_note_editor_v1h import clean_story,complete_lead,useful_summary
    from morning_note_editor_v1c import compact
    from stock_news_v3184 import canonical_url
    out=[]
    for row in fresh_rows(raw,cutoff,() if extended_watch(cutoff) else previous,raw=True,hours=news_hours('watch',cutoff)):
        code=next((c for c in values if matches(row,c)),None)
        url=canonical_url(row.get('link'))
        if not code or not url or not row.get('source'):continue
        x=dict(title=row['title'],summary=row.get('desc',''),symbol=code,url=url,source=row['source'],published_at=str(row['date']))
        edited=clean_story(compact(x))
        if not useful_summary(edited):edited=clean_story({**x,'summary':complete_lead(x['summary'])})
        if useful_summary(edited):
            from morning_note_investment_v1j10h import active,annotate
            if active(cutoff):edited=annotate(edited,cutoff,hours=news_hours('watch',cutoff),add_note=True)
            out.append(edited)
    return out


def same(a,b):
    from stock_news_v3184 import canonical_url
    from morning_note_editor_v1c import duplicate
    from morning_note_editorial_v1j import same_company_event
    from morning_note_editorial_v1j4 import meeting
    ma,mb=meeting(a),meeting(b)
    if canonical_url(a.get('url')) and canonical_url(a.get('url'))==canonical_url(b.get('url')):return True
    if a.get('symbol') and b.get('symbol') and a['symbol']!=b['symbol']:return False
    years=lambda r:set(re.findall(r'\b20\d{2}\b',str(r.get('title',''))+' '+str(r.get('summary',''))))
    ya,yb=years(a),years(b)
    return bool(duplicate(a['title'],b['title']) or same_company_event(a,b) or (ma and mb and ma==mb and not (ya and yb and ya.isdisjoint(yb))))


def priority(row):
    from morning_note_v1 import fold
    from morning_note_editor_v1h import company_priority
    t=fold(row.get('title',''))
    low=any(x in t for x in ('giay moi','tin nhan','phuong thuc gui','thay doi dia chi','thay doi thong tin lien he','trieu tap dai hoi','trieu tap dhdcd'))
    material=any(x in t for x in ('loi nhuan','doanh thu','co tuc','tang von','du an','hop dong','sap nhap','m&a'))
    return company_priority(row)- (45 if low and not material else 0)


def select(groups,values,cutoff,*,pool=(),previous=(),watch_history=(),keep_sections=False):
    """Reserve one fresh real story per owner ticker; then choose 1+3 distinct auto stories."""
    from morning_note_v1i import fresh_rows,news_hours,is_repeat
    from morning_note_editor_v1h import clean_story,useful_summary
    from stock_news_v3184 import canonical_url
    from morning_note_editorial_v1j4 import curate
    vals=symbols(values);out=curate({k:list(groups.get(k,[])) for k in ('world','macro','company')})
    if keep_sections:
        for k in ('world','macro'):out[k]=deepcopy(groups.get(k,[]))
    seen=out['world']+out['macro']; candidates=[]
    extended=extended_watch(cutoff)
    # Past published stories may be reused only in a watch slot, never as new daily news.
    past=list(previous)+list(watch_history)
    history_pool=[r for r in past if any(matches(r,c) for c in vals)] if extended else []
    active_pool=list(groups.get('company',[]))+watch_rows(groups)+list(pool)
    for r in fresh_rows(active_pool+history_pool,cutoff,() if extended else previous,hours=news_hours('watch',cutoff)):
        x=clean_story(r)
        if useful_summary(x) and canonical_url(x.get('url')) and x.get('source'):candidates.append(x)
    from morning_note_investment_v1j10h import active as research_active, evaluate, order
    research=research_active(cutoff)
    if research:
        candidates=[r for r in candidates if evaluate(r,cutoff,hours=news_hours('watch',cutoff))['eligible']]
        candidates.sort(key=lambda r:order(r,cutoff,hours=news_hours('watch',cutoff)),reverse=True)
    else:candidates.sort(key=lambda r:(priority(r), 'vpbank' in str(r.get('source','')).casefold(), str(r.get('published_at',''))),reverse=True)
    watch=[]
    for code in vals:
        eligible=[r for r in candidates if matches(r,code) and not any(same(r,x) for x in seen)]
        if extended:
            from morning_note_editorial_v1j import stamp
            # Material news only; newest first within each expansion tier.
            if research:
                eligible.sort(key=lambda r:order(r,cutoff,hours=news_hours('watch',cutoff)),reverse=True)
            else:
                eligible=[r for r in eligible if priority(r)>=30]
                eligible.sort(key=lambda r:(stamp(r['published_at']),priority(r)),reverse=True)
            chosen=next((r for days in WATCH_WINDOWS for r in eligible if stamp(r['published_at'])>=cutoff-timedelta(days=days)),None)
        else:chosen=next(iter(eligible),None)
        if chosen:
            chosen=dict(chosen)
            if extended and is_repeat(chosen,past):chosen['watch_reused']=True
            seen.append(chosen)
        watch.append({'symbol':code,'story':deepcopy(chosen) if chosen else None})
    auto=[]
    active_urls={canonical_url(r.get('url')) for r in active_pool if isinstance(r,dict)}
    daily_candidates=sorted(candidates,key=lambda r:order(r,cutoff),reverse=True) if research else candidates
    for r in daily_candidates:
        from morning_note_editor_v1h import exchange_event
        if extended and (canonical_url(r.get('url')) not in active_urls or r.get('watch_reused')):continue
        if not fresh_rows([r],cutoff,previous,hours=news_hours('company',cutoff)) or (not research and priority(r)<=0) or any(same(r,x) for x in seen) or (exchange_event(r) and any(exchange_event(x) for x in seen)):continue
        if research and not evaluate(r,cutoff)['eligible']:continue
        # Keep different issuers for the automatic cards if possible; selected issuers may
        # appear only for a distinct event, never by stealing the reserved watch story.
        if any(r.get('symbol') and r.get('symbol')==x.get('symbol') for x in auto):continue
        auto.append(r);seen.append(r)
        if len(auto)==4:break
    if research:
        from morning_note_research_v1j10i import select_companies
        daily=[r for r in daily_candidates if canonical_url(r.get('url')) in active_urls and not r.get('watch_reused')]
        from morning_note_unified_v1j10j import active as unified_active, choose
        if unified_active(cutoff):
            # Internal watch symbols do not reserve any public slots.
            auto,_=choose(daily,cutoff,seen=out['world']+out['macro'],previous=previous)
        else:
            auto,_=select_companies(daily,cutoff,watch=vals,seen=out['world']+out['macro']+[w['story'] for w in watch if w['story']],previous=previous)
    out['company']=auto;out['watch']=watch
    return out


def preserve(groups,out,cutoff=None):
    """Pass watch slots across presentation, refresh, finalization and archive load."""
    from morning_note_editor_v1h import clean_story,useful_summary
    from stock_news_v3184 import canonical_url
    from morning_note_twostage_v1j2 import at
    from morning_note_v1i import news_hours
    if 'watch' not in groups:return out
    vals=watched(groups); rows=[]
    unified=any(r.get('mn_unified_company') for r in out.get('company',[]) if isinstance(r,dict))
    seen=sum((list(out.get(k,[])) for k in (('world','macro') if unified else ('world','macro','company'))),[])
    for code,s in zip(vals,slots(groups)):
        r=s.get('story'); valid=False
        if isinstance(r,dict):
            try:
                stamp=at(r['published_at']);valid=(cutoff is None or cutoff-timedelta(hours=news_hours('watch',cutoff))<=stamp<=cutoff) and matches(r,code) and useful_summary(r) and bool(r.get('source') and canonical_url(r.get('url'))) and not any(same(r,x) for x in seen)
            except (KeyError,ValueError,TypeError):pass
        r=clean_story(r) if valid else None
        if r:seen.append(r)
        rows.append({'symbol':code,'story':r})
    out['watch']=rows;return out


def card_rows(groups):
    return [dict(s['story'],symbol=s['symbol']) if s.get('story') else {'symbol':s['symbol'],'title':'Chưa có tin mới phù hợp','summary':EMPTY,'missing':True} for s in slots(groups)]


def owner_editor(st,local,day,now,cutoff,codes,groups,previous,rss_loader,*,config_only=False,news_refreshed_at=None):
    from morning_note_editions_v1j7 import owner_enabled
    from morning_note_opinion_v1j6 import owner_store
    from morning_note_twostage_v1j2 import at
    if not owner_enabled(local):return groups,False
    store=owner_store(local);own=latest(store,day);cfg=config(store,day)
    original=watched(groups)
    initial=cfg['symbols'] if cfg is not None else original
    token=own['sha256'] if own else None
    with st.expander('Cấu hình 3 cổ phiếu theo dõi (quản trị local)',expanded=False):
        st.caption('Mỗi mã một tin quan trọng gần nhất: 7 → 15 → 30 ngày, có ngày và nguồn; không lấy tin sau mốc bản tin. Bản đã chốt không ghi đè.')
        options=['']+sorted(set(codes)|set(initial))
        with st.form(f'mn_watch_{day}_{token or "new"}'):
            cols=st.columns(3); vals=[col.selectbox(f'Cổ phiếu {i+1}',options,index=options.index(initial[i]) if i<len(initial) else 0,key=f'mn_watch_code_{day}_{token}_{i}') for i,col in enumerate(cols)]
            use_default=st.checkbox('Dùng danh sách này cho các bản tin tiếp theo',value=day>=now.date(),disabled=day<now.date(),key=f'mn_watch_default_{day}_{token}')
            submit=st.form_submit_button('Lưu danh sách' if config_only else 'Lưu danh sách và tìm tin')
        if submit:
            vals=symbols(vals,codes); raw=[];result=None
            if not config_only:
                try:raw,_,ok,total=rss_loader();st.caption(f'RSS: {ok}/{total} nguồn')
                except Exception as exc:st.warning('Chưa tải được RSS: '+type(exc).__name__)
                from morning_note_v1 import stories
                if vals and (day==now.date() or extended_watch(cutoff)):
                    from morning_note_news_v1j10 import discover
                    raw,errors,audit=discover(raw,vals,cutoff,include_topics=False)
                    st.caption(audit['detail'])
                    if errors:st.caption('Nguồn tìm theo mã: '+ '; '.join(errors))
                pool=stories(raw,cutoff,set(codes),limit=24).get('company',[])+candidate_rows(raw,cutoff,vals,previous)
                from morning_note_v1i import watch_archive
                result=select(groups,vals,cutoff,pool=pool,previous=previous,watch_history=watch_archive((local,),day,cutoff),keep_sections=True)
            own=save(store,day,vals,now,expected=token,result=result,asof=cutoff)
            if use_default and day>=now.date():
                old=latest(store,DEFAULT_KEY)
                if not old or old['symbols']!=vals:save(store,DEFAULT_KEY,vals,now,expected=old['sha256'] if old else None,effective=day)
            st.success('Đã lưu '+str(day)+' · phiên bản '+str(own['version']))
        if own:st.caption('Danh sách ngày này: '+(', '.join(own['symbols']) or 'Không chọn mã')+' · phiên bản '+str(own['version']))
    # Newer scheduled collection wins unless the owner has a later explicit revision.
    if not config_only and own and own.get('result') is not None and at(own['asof'])>=cutoff and (not news_refreshed_at or at(own['updated_at'])>=at(news_refreshed_at)):
        # Only overlay the corporate section, never market data, world/macro or opinion.
        result={**groups,'company':own['result']['company'],'watch':own['result']['watch']}
        return result,result!=groups
    return groups,False
