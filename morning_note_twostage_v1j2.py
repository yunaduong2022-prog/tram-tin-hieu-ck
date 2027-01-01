"""Two collection runs, then a network-free editorial finalization (storage excepted).
All stage snapshots immutable. Research candidates remain review-only.
"""
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from copy import deepcopy
import argparse
import hashlib
import json
import os
import re
from zoneinfo import ZoneInfo

VN = timezone(timedelta(hours=7))
GROUPS = ('world', 'macro', 'company')
INTL = ('^DJI', '^GSPC', '^IXIC', 'DX-Y.NYB', 'GC=F')
REQUIRED = ('Độ rộng HOSE', 'GT giao dịch HOSE', 'GT khớp lệnh HOSE', 'GT thỏa thuận HOSE', 'Khối ngoại HOSE', 'Tự doanh HOSE')
WINDOWS = {'evening': (time(21), time(23, 59)), 'morning': (time(7), time(7, 30)), 'final': (time(7, 30), time(8, 15))}


# Effective from the first V1J5 issue; old archive/stage hashes remain valid.
CHANGE_DAY=date(2026,12,31)

def morning_time(day):return time(8,15) if day>=CHANGE_DAY else time(7)
def final_time(day):return time(8,20) if day>=CHANGE_DAY else time(7,30)

def at(value):
    d = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
    if d.tzinfo is None:
        raise ValueError('Timestamp requires timezone')
    return d.astimezone(VN)


def issue_for(stage, now):
    now = at(now)
    return now.date() + timedelta(days=stage == 'evening')


def schedule_check(stage, day, now, *, catchup=False):
    from market_calendar import calendar_verified, is_trading_day
    now = at(now)
    if day.weekday()<5 and not calendar_verified(day):raise ValueError('Trading calendar year not verified: '+str(day.year))
    if catchup:
        start = datetime.combine(day-timedelta(days=1), time(21), VN) if stage=='evening' else datetime.combine(day,morning_time(day) if stage=='morning' else final_time(day),VN)
        end = datetime.combine(day,morning_time(day) if stage=='evening' else time(21),VN)
        if not start <= now < end:raise ValueError('Outside catch-up window: '+stage)
    else:
        if issue_for(stage, now) != day:raise ValueError('Wrong issue date for stage; no historical live reconstruction')
        lo, hi = WINDOWS[stage]
        if day>=CHANGE_DAY and stage!='evening':
            lo,hi=(morning_time(day),final_time(day)) if stage=='morning' else (final_time(day),time(21))
        if not lo <= now.time() < hi:raise ValueError('Outside stage window: '+stage)
    if day.weekday() >= 5:
        return False
    if not calendar_verified(day):
        raise ValueError('Trading calendar year not verified: '+str(day.year))
    return bool(is_trading_day(day))


def cutoff(day):
    return datetime.combine(day, final_time(day), VN)


def digest(doc):
    return hashlib.sha256(json.dumps(doc, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def stage_doc(stage, day, observed, payload, parent=None, *, catchup=False):
    if stage not in ('evening','morning') or not schedule_check(stage, day, observed, catchup=catchup):
        raise ValueError('Invalid stage')
    doc = dict(schema=1, issue=str(day), stage=stage, observed_at=at(observed).isoformat(), parent=parent, payload=json.loads(json.dumps(payload,ensure_ascii=False,allow_nan=False)))
    if catchup:doc['catchup']=True
    doc['sha256'] = digest(doc)
    validate_stage(doc,stage,day,parent)
    return doc


def validate_stage(doc, stage, day, parent=None):
    if not isinstance(doc, dict):
        raise ValueError('Missing stage: '+stage)
    body = {k:v for k,v in doc.items() if k != 'sha256'}
    if (doc.get('schema') != 1 or doc.get('stage') != stage or doc.get('issue') != str(day)
            or doc.get('sha256') != digest(body) or doc.get('parent') != parent
            or not schedule_check(stage, day, at(doc['observed_at']),catchup=doc.get('catchup') is True) or not isinstance(doc.get('payload'),dict)):
        raise ValueError('Invalid stage identity/time/hash/parent: '+stage)
    payload=doc['payload']
    for k in GROUPS:
        for row in payload.get('groups',{}).get(k,[]):
            if at(row['published_at'])>at(doc['observed_at']):raise ValueError('Story after stage observation')
    from morning_note_watch_v1j8 import watched,watch_rows
    watched(payload.get('groups',{}))
    for row in watch_rows(payload.get('groups',{})):
        if at(row['published_at'])>at(doc['observed_at']):raise ValueError('Watch story after stage observation')
    return payload


class Store:
    """Private stage storage; local mode for rehearsal, R2 for separate CI runners."""
    def __init__(self, local=None, s3=None, conf=None):
        self.local=Path(local) if local is not None else None
        self.s3=s3; self.conf=conf
        if self.local is None and (s3 is None or conf is None):
            raise ValueError('Private R2 configuration required')

    def key(self, day, stage):
        return f'morning-note/v1j2/{day}/{stage}.json'

    def get(self, day, stage):
        key=self.key(day,stage)
        if self.local is not None:
            path=self.local/key
            if not path.exists():return None
            return json.loads(path.read_text(encoding='utf-8'))
        from botocore.exceptions import ClientError
        try:
            response=self.s3.get_object(Bucket=self.conf['bucket'],Key=self.conf['prefix']+'/'+key)
            with response['Body'] as f:raw=f.read(2_000_001)
            if len(raw)>2_000_000:raise ValueError('Stage object too large')
            return json.loads(raw)
        except ClientError as e:
            if e.response.get('Error',{}).get('Code') in ('NoSuchKey','404','NotFound'):return None
            raise

    def put(self,day,stage,doc):
        key=self.key(day,stage); raw=json.dumps(doc,ensure_ascii=False,indent=2,allow_nan=False).encode()
        if len(raw)>2_000_000:raise ValueError('Stage object too large')
        if self.local is not None:
            import tempfile
            path=self.local/key;path.parent.mkdir(parents=True,exist_ok=True)
            fd,tmp=tempfile.mkstemp(dir=path.parent)
            try:
                with os.fdopen(fd,'wb') as f:f.write(raw)
                try:os.link(tmp,path)
                except FileExistsError:
                    if digest(self.get(day,stage))!=digest(doc):raise ValueError('Immutable stage already exists') from None
            finally:os.unlink(tmp)
            return
        from botocore.exceptions import ClientError
        try:self.s3.put_object(Bucket=self.conf['bucket'],Key=self.conf['prefix']+'/'+key,Body=raw,ContentType='application/json',IfNoneMatch='*')
        except ClientError as e:
            if e.response.get('ResponseMetadata',{}).get('HTTPStatusCode')!=412 or digest(self.get(day,stage))!=digest(doc):raise


def r2_store():
    from r2_bridge import config_from_mapping,client
    names={'account_id':'ACCOUNT_ID','bucket':'BUCKET','access_key_id':'ACCESS_KEY_ID','secret_access_key':'SECRET_ACCESS_KEY'}
    values={k:os.environ.get('MIN_MN_R2_'+v,'') for k,v in names.items()}
    values['prefix']=os.environ.get('MIN_MN_R2_PREFIX') or 'min-stock-data'
    conf=config_from_mapping({'market_sync':values})
    return Store(s3=client(conf),conf=conf)


def expected_vn(day):
    from market_calendar import previous_session, calendar_verified
    d=previous_session(day).date()
    if not calendar_verified(d):raise ValueError('Previous session calendar not verified')
    return d


def expected_us(day):
    # Conservative weekday baseline; holiday exceptions need separately verified calendar.
    d=day-timedelta(days=1)
    while d.weekday()>=5:d-=timedelta(days=1)
    return d


def intl_quotes(rows, day, observed, *, morning):
    import morning_note_v1 as m
    out=m.international(rows,day); observed=at(observed)
    if not morning:
        for q in out.values():q['source']+=' · tạm tính tối, chưa chốt'
        return out
    # Yahoo daily series can contain a partial bar. Require quote timestamp on
    # the expected US session and at/after 16:00 ET for equity indices.
    expected=expected_us(day); by={r.get('symbol'):r for r in rows if isinstance(r,dict)}
    for code in list(out):
        r=by.get(code,{}); q=out[code]
        try:
            stamp=datetime.fromtimestamp(int(r['market_time']),timezone.utc)
            et=stamp.astimezone(ZoneInfo('America/New_York'))
            if stamp>observed or date.fromisoformat(q['day'])!=expected or et.date()!=expected or et.time()<time(16):raise ValueError()
        except (KeyError,TypeError,ValueError,OverflowError,OSError):out.pop(code,None)
        else:q['observed_at']=observed.isoformat();q['market_time']=stamp.isoformat()
    return out


def diversify(groups):
    from morning_note_editor_v1h import display_groups,topic
    from morning_note_v1 import fold
    from morning_note_editorial_v1j4 import curate
    result=curate(groups)
    for group in ('world','macro'):
        seen=set(); keep=[]
        for row in result[group]:
            t=topic(row,group); title=fold(row['title'])
            if group=='macro' and 'lai suat' in title:t='rates'
            if t and t in seen:continue
            if t:seen.add(t)
            keep.append(row)
        result[group]=keep
    return result


def aligned_wall(groups, quotes, observed):
    from morning_note_editor_v1h import topic
    from morning_note_v1 import pct
    codes=INTL[:3]
    if not all(c in quotes for c in codes):return groups
    q=[quotes[c] for c in codes]; ds={x['day'] for x in q}
    if len(ds)!=1 or any(x.get('change') is None for x in q):return groups
    day=date.fromisoformat(q[0]['day']); moves=[x['change'] for x in q]
    direction='đồng loạt giảm' if all(x<0 for x in moves) else 'đồng loạt tăng' if all(x>0 for x in moves) else 'diễn biến trái chiều'
    row=dict(title='Wall Street '+direction,summary=f'Phiên {day:%d/%m/%Y}, Dow Jones {pct(moves[0])}, S&P 500 {pct(moves[1])} và Nasdaq {pct(moves[2])} (giá đóng cửa tham khảo).',url='https://finance.yahoo.com/quote/%5EDJI/history/',source='Yahoo Finance · tổng hợp 3 chỉ số',published_at=at(observed).isoformat(),symbol='')
    result=deepcopy(groups); result['world']=[row]+[x for x in result['world'] if topic(x,'world')!='wall']
    return diversify(result)


def news_merge(old,new,observed,previous=()):
    from morning_note_v1i import fresh_rows,news_hours
    from morning_note_editor_v1c import duplicate
    from morning_note_editorial_v1j import same_company_event
    from morning_note_editor_v1h import editorial_score
    from stock_news_v3184 import canonical_url
    from morning_note_quality_v1j10g import compatible
    pool={k:[r for r in fresh_rows(old.get(k,[]),observed,previous,hours=news_hours(k,observed)) if compatible(r.get('title'),r.get('summary'))] for k in GROUPS}
    for k in GROUPS:
        for row in fresh_rows(new.get(k,[]),observed,previous,hours=news_hours(k,observed)):
            if not compatible(row.get('title'),row.get('summary')):continue
            matches=[x for x in pool[k] if canonical_url(x['url'])==canonical_url(row['url']) or duplicate(x['title'],row['title']) or (k=='company' and same_company_event(x,row))]
            if matches:
                # Same URL is not new evidence. For distinct URLs retain the newer
                # story when it has at least equivalent editorial relevance.
                if any(canonical_url(x['url'])==canonical_url(row['url']) for x in matches):continue
                if any(at(x['published_at'])>=at(row['published_at']) or editorial_score(x,k)>editorial_score(row,k) for x in matches):continue
                pool[k]=[x for x in pool[k] if x not in matches]
            pool[k].append(row)
    return diversify(pool)


def market_errors(payload,day):
    from morning_note_v1 import num
    errors=[]; session=expected_vn(day); quotes=payload.get('quotes',{}); facts=payload.get('facts',[])
    if payload.get('session')!=str(session):errors.append('Missing exact previous VN session')
    for code in ('VNINDEX','VN30'):
        q=quotes.get(code,{})
        if q.get('day')!=str(session) or num(q.get('price')) is None or num(q.get('price'))<=0 or num(q.get('change')) is None:errors.append('Missing VN index: '+code)
    f={k:(v,s) for k,v,s in facts}
    if len(f)!=len(facts):errors.append('Duplicate EOD fields')
    for k in REQUIRED:
        if k not in f or not f[k][1]:errors.append('Missing '+k)
    if 'Đối chiếu tổng GTGD' in f:errors.append('Unresolved turnover scope discrepancy')
    keys=REQUIRED[1:4]
    if all(k in f for k in keys):
        try:
            if not all(re.fullmatch(r'\d[\d.,]* tỷ',f[k][0]) for k in keys):raise ValueError()
            a,b,c=(float(f[k][0][:-3].replace('.','').replace(',','.')) for k in keys)
            if abs(a-b-c)>.16 or b<=0 or c<0:errors.append('Turnover arithmetic mismatch')
            sources={f[k][1] for k in keys}
            # V1J1 uses this explicit scope label for reviewed HOSE exchange totals.
            # A VNINDEX/SSI daily-index row cannot be promoted to whole exchange.
            if len(sources)!=1 or not all('HOSE · Bảng giao dịch toàn thị trường' in s or s.startswith('Đối soát đa nguồn · HOSE_ALL · ') for s in sources):errors.append('Whole-HOSE turnover not verified')
        except (TypeError,ValueError):errors.append('Invalid turnover values')
    if any('chưa khớp tổng' in s or 'tham khảo' in s.casefold() for k,_,s in facts if k=='Khối ngoại HOSE'):errors.append('Foreign flow not reconciled')
    return errors


def final_errors(payload,day,*,asof=None):
    from morning_note_v1 import num
    from morning_note_v1i import fresh_rows,news_hours
    from morning_note_editor_v1h import useful_summary
    asof=asof or cutoff(day)
    errors=market_errors(payload,day)
    if payload.get('rss_ok',0)<=0 or payload.get('rss_ok')!=payload.get('rss_total'):errors.append('Morning RSS coverage incomplete')
    if payload.get('distribution_confirmed') is not True:errors.append('Distribution authorization not configured')
    for code in INTL:
        q=payload.get('quotes',{}).get(code,{})
        try:
            observed=at(q['observed_at']); market=at(q['market_time']).astimezone(ZoneInfo('America/New_York'))
            time_ok=(datetime.combine(day,morning_time(day),VN)<=observed<=asof and market.date()==expected_us(day) and market.time()>=time(16) and market<=observed)
        except (ValueError,KeyError,TypeError):time_ok=False
        if not time_ok or q.get('day')!=str(expected_us(day)) or num(q.get('price')) is None or num(q.get('price'))<=0 or num(q.get('change')) is None or code not in payload.get('morning_intl',[]):errors.append('International quote not refreshed: '+code)
    for k in GROUPS:
        rows=payload.get('groups',{}).get(k,[])
        if not rows or len(fresh_rows(rows,asof,hours=news_hours(k,asof)))!=len(rows) or not all(useful_summary(x) and x.get('url') and x.get('source') for x in rows):errors.append('Missing/stale story: '+k)
        from morning_note_quality_v1j10g import compatible
        if day>=CHANGE_DAY and any(not compatible(x.get('title'),x.get('summary')) for x in rows):errors.append('Headline/summary topic mismatch: '+k)
    from morning_note_watch_v1j8 import watch_rows,watched,matches
    try:
        watched(payload.get('groups',{}))
        for slot in payload.get('groups',{}).get('watch',[]):
            row=slot.get('story')
            if row is not None and (len(fresh_rows([row],asof,hours=news_hours('watch',asof)))!=1 or not useful_summary(row) or not row.get('url') or not row.get('source') or not matches(row,slot['symbol'])):errors.append('Invalid watch story: '+slot['symbol'])
    except (KeyError,TypeError,ValueError):errors.append('Invalid watchlist')
    return errors


def load_verified_facts(root,session,close):
    """Optional owner-verified whole-HOSE evidence. Never infer from VNINDEX.
    File is explicit input, not a web scraper or automatically approved claim.
    """
    from morning_note_v1 import read_json,fmt,num
    r=read_json(Path(root)/'min_morning_note'/'verified_eod_v1j2'/f'{session}.json')
    if not r:return None
    from urllib.parse import urlsplit
    try:
        url=r['source_url']; host=urlsplit(url).hostname or ''
        if (r['date']!=str(session) or r['scope']!='HOSE_ALL' or r['owner_verified'] is not True or urlsplit(url).scheme!='https' or not (host=='hsx.vn' or host.endswith('.hsx.vn') or host=='cafef.vn' or host.endswith('.cafef.vn')) or num(r['index_close']) is None or num(close) is None or abs(float(r['index_close'])-float(close))>.02):raise ValueError()
        vals=[r[k] for k in ('total_vnd','matched_vnd','deal_vnd')]
        if any(type(v) is not int or v<0 for v in vals) or vals[0]!=vals[1]+vals[2] or vals[1]<=0:raise ValueError()
        src='HOSE · Bảng giao dịch toàn thị trường · '+url
        return [(k,fmt(v/1e9,2)+' tỷ',src) for k,v in zip(REQUIRED[1:4],vals)]+[('Tỷ trọng thỏa thuận',fmt(100*vals[2]/vals[0],1)+'%',src)]
    except (KeyError,ValueError,TypeError,ZeroDivisionError):raise ValueError('Invalid owner-verified whole-HOSE evidence') from None


def collect(day,stage,old=None,*,root=None,domestic_override=None,watch_symbols=None,previous_roots=(),now_fn=lambda:datetime.now(VN)):
    import pandas as pd
    import morning_note_v1 as m
    from morning_note_news_v1b import fetch
    from morning_note_v1i import previous_stories,fresh_rows,with_foreign,with_liquidity,news_hours,watch_archive
    from morning_note_research_v1e import merge_verified,manual_notes
    from morning_note_research_v1g import collect as research_collect
    root=Path(root or m.ROOT/'data'); dest=root/'min_morning_note'
    raw=pd.read_csv(root/'eod_prices.csv',encoding='utf-8-sig',usecols=['Mã','Ngày','Giá đóng cửa'])
    codes=set(raw['Mã'].astype(str).str.strip().str.upper())-{'VNINDEX','VN30','VN100','VNMIDCAP','VNSMALLCAP'}
    # Reuse valid domestic facts, retry incomplete ones once in morning.
    if domestic_override is not None:
        quotes=deepcopy(domestic_override['quotes']);session=date.fromisoformat(domestic_override['session']) if domestic_override['session'] else None;facts=deepcopy(domestic_override['facts'])
    elif old and not market_errors(old,day):
        quotes={k:deepcopy(old['quotes'][k]) for k in ('VNINDEX','VN30')};session=date.fromisoformat(old['session']);facts=deepcopy(old['facts'])
        current, current_session=m.indices(m.load_index_frame(None,raw=raw,root=root),day)
        if current_session!=session or any(abs(current.get(k,{}).get('price',0)-quotes[k]['price'])>.005 for k in ('VNINDEX','VN30')):
            raise ValueError('Domestic index changed since evening; review required')
        v=load_verified_facts(root,session,quotes['VNINDEX']['price'])
        if v and {k:value for k,value,_ in v}!={k:value for k,value,_ in facts if k in {x[0] for x in v}}:
            raise ValueError('Verified turnover changed since evening; review required')
        local_facts=m.market(session,quotes['VNINDEX']['price'],root)
        existing={k:value for k,value,_ in facts}
        if any(k in existing and value!=existing[k] for k,value,source in local_facts if k in ('Độ rộng HOSE','Tự doanh HOSE','Khối ngoại HOSE') and 'chưa khớp tổng' not in source):
            raise ValueError('Domestic flows/breadth changed since evening; review required')
    else:
        quotes,session=m.indices(m.load_index_frame(None,raw=raw,root=root),day)
        close=quotes.get('VNINDEX',{}).get('price')
        facts=with_foreign(with_liquidity(m.market(session,close,root),session,close,allow_fetch=True),session,root,allow_fetch=True,close=close)
        verified=load_verified_facts(root,session,close) if session else None
        if verified:
            replace=set(REQUIRED[1:4])|{'Tỷ trọng thỏa thuận','Khớp lệnh so phiên trước','Khớp lệnh so TB20','Đối chiếu tổng GTGD'}
            facts=[f for f in facts if f[0] not in replace]+verified
    # Bypass Streamlit's cached intraday quotes for the scheduled morning stage.
    if stage=='morning' and day>=CHANGE_DAY:
        from morning_note_news_v1j9 import live_quotes
        rows=live_quotes()
    else:
        from us_overnight_macro import _fetch_all
        rows,_=_fetch_all()
    quote_observed=at(now_fn()); intl=intl_quotes(rows,day,quote_observed,morning=stage=='morning')
    if stage=='morning' and day>=CHANGE_DAY:
        missing=[k for k in INTL[:3] if k not in intl]
        if missing:raise ValueError('International close missing: '+', '.join(missing))
    if old and not (stage=='morning' and day>=CHANGE_DAY):
        quotes.update({k:deepcopy(v) for k,v in old['quotes'].items() if k in INTL})
    quotes.update(intl)
    items,errors,ok,total=fetch()
    from morning_note_watch_v1j8 import watched
    vals=watch_symbols if watch_symbols is not None else watched(old.get('groups',{})) if old else []
    if day>=CHANGE_DAY:
        from morning_note_news_v1j9 import extra_feeds
        from morning_note_news_v1j10 import discover
        more,extra_errors=extra_feeds();items+=more;errors+=extra_errors
        items,news_errors,news_audit=discover(items,vals,at(now_fn()));errors+=news_errors
    else:news_audit=None
    try:reports,health=research_collect(day)
    except Exception as exc:reports=[];health=[{'source':'Research','state':'error','detail':type(exc).__name__}]
    if news_audit is not None:health=[news_audit]+health
    observed=at(now_fn()); previous=previous_stories((dest,*previous_roots),day,observed)
    groups=m.stories(fresh_rows(items,observed,previous,raw=True,hours=news_hours('company',observed)),observed,codes,limit=24)
    from morning_note_watch_v1j8 import candidate_rows,watch_rows,watched,select
    pool=list(groups.get('company',[]))
    groups=merge_verified(groups,reports,observed,codes,manual_notes(dest/'research_editorial.json',observed,codes),editorial_v1j=True,previous=previous)
    groups=news_merge(old.get('groups',{}) if old else {},groups,observed,previous)
    if stage=='morning':groups=aligned_wall(groups,intl,quote_observed)
    vals=watch_symbols if watch_symbols is not None else watched(old.get('groups',{})) if old else []
    old_groups=old.get('groups',{}) if old else {}
    pool+=old_groups.get('company',[])+watch_rows(old_groups)+candidate_rows(items,observed,vals,previous)
    groups=select(groups,vals,observed,pool=pool,previous=previous,watch_history=watch_archive((dest,*previous_roots),day,observed))
    from morning_note_investment_v1j10h import active,selection_audit
    if active(observed):health=[selection_audit(groups,observed,pool=pool)]+health
    # Store only reference metadata, never full PDF text or unreviewed claims.
    from morning_note_research_v1e import stamp
    refs=[{k:r[k] for k in ('source','title','url','report_date','published_at','document_type','content_state','discovery','publication_time_status') if k in r} for r in reports if stamp(r.get('published_at')) and stamp(r.get('published_at'))<=observed and not r.get('reference_only')]
    return dict(quotes=quotes,session=str(session) if session else None,facts=facts,groups=groups,rss_ok=ok,rss_total=total,rss_errors=errors,research=refs,research_health=health,morning_intl=list(intl) if stage=='morning' else [],distribution_confirmed=os.environ.get('MIN_MN_DISTRIBUTION_CONFIRMED')=='true'),observed


def execute(stage,day,store,archive,*,now_fn=lambda:datetime.now(VN),collector=collect,export_dir=None,catchup=False):
    from morning_note_archive_v1b import snapshot,save_once
    now=at(now_fn());archive=Path(archive)
    if not schedule_check(stage,day,now,catchup=catchup):return 'SKIP: non-trading day'
    target=archive/f'{day}.json'
    if target.exists():return 'SKIP: immutable public archive already exists'
    evening=store.get(day,'evening')
    if stage=='evening':
        if evening is not None:validate_stage(evening,'evening',day);return 'SKIP: evening exists'
        payload,observed=collector(day,stage,now_fn=now_fn)
        store.put(day,stage,stage_doc(stage,day,observed,payload,catchup=catchup));return 'EVENING SAVED'
    old=validate_stage(evening,'evening',day) if evening is not None or not catchup else None
    parent=evening['sha256'] if evening is not None else None
    morning=store.get(day,'morning')
    if stage=='morning':
        if morning is not None:validate_stage(morning,'morning',day,parent);return 'SKIP: morning exists'
        payload,observed=collector(day,stage,old,now_fn=now_fn)
        store.put(day,stage,stage_doc(stage,day,observed,payload,parent,catchup=catchup));return 'MORNING SAVED'
    payload=deepcopy(validate_stage(morning,'morning',day,parent))
    asof=max(cutoff(day),at(morning['observed_at'])) if catchup else cutoff(day)
    if asof>now:raise ValueError('Morning observation after final time')
    # Final phase has no data collection. Drop items that aged out before 07:30.
    from morning_note_v1i import fresh_rows,news_hours
    from morning_note_watch_v1j8 import preserve
    original_groups=payload['groups']
    filtered={k:fresh_rows(original_groups.get(k,[]),asof,hours=news_hours(k,asof)) for k in GROUPS}
    if 'watch' in original_groups:filtered['watch']=original_groups['watch']
    payload['groups']=preserve(original_groups,diversify(filtered),asof)
    problems=final_errors(payload,day,asof=asof)
    if problems:raise ValueError('FINAL BLOCKED: '+'; '.join(problems))
    if os.environ.get('MIN_MN_AUTO_PUBLISH_ENABLED')!='true':raise ValueError('Publication not enabled')
    if os.environ.get('MIN_MN_DISTRIBUTION_CONFIRMED')!='true':raise ValueError('Current distribution authorization not enabled')
    from morning_note_watch_v1j8 import selected,watched
    from morning_note_opinion_v1j6 import owner_store
    base=getattr(store,'base',store)
    watch_store=base if getattr(base,'s3',None) is not None else owner_store(archive)
    requested=selected(watch_store,day)
    if requested is not None and requested!=watched(payload['groups']):raise ValueError('FINAL BLOCKED: watchlist changed after collection; owner review required')
    session=date.fromisoformat(payload['session']); status=f'V1J2 · chốt tự động {final_time(day):%H:%M} · nguồn đã qua điều kiện kỹ thuật; không phải phê duyệt của chuyên viên'
    if catchup:status='V1J3 · chốt tự động lúc '+now.strftime('%H:%M')+' GMT+7 · mốc dữ liệu '+asof.strftime('%H:%M')+' GMT+7'
    doc=snapshot(day,asof,payload['quotes'],session,payload['facts'],payload['groups'],status,now,payload.get('research'),payload.get('research_health'))
    from morning_note_opinion_v1j6 import final_opinion
    opinion=final_opinion(store,archive,day)
    if opinion:doc.update(opinion=opinion['text'],opinion_version=opinion['version'],opinion_sha256=opinion['sha256'])
    doc['v1j2']={'evening_sha256':parent,'morning_sha256':morning['sha256'],'morning_observed_at':morning['observed_at']}
    if catchup:doc['v1j3']={'catchup':True,'morning_observed_at':morning['observed_at'],'data_cutoff':asof.isoformat()}
    # Private backup first; if Git push fails, same stage payload can be inspected.
    # Final timestamp may vary on retry, so reuse byte-equivalent stored final.
    prior=store.get(day,'final')
    if prior is not None:
        if {k:v for k,v in prior.items() if k not in ('created_at','status')}!={k:v for k,v in json.loads(json.dumps(doc)).items() if k not in ('created_at','status')}:raise ValueError('Conflicting final backup')
        doc=prior
    else:store.put(day,'final',doc)
    status=doc['status']
    if export_dir:
        from morning_note_export_v1b import export
        from morning_note_v1 import render_html
        out=Path(export_dir);out.mkdir(parents=True,exist_ok=True)
        png,pdf=export(day,payload['quotes'],session,payload['facts'],payload['groups'],status,opinion=doc.get('opinion',''))
        stem=f'MIN_Morning_Note_{day}'
        (out/(stem+'.png')).write_bytes(png);(out/(stem+'.pdf')).write_bytes(pdf)
        (out/(stem+'.html')).write_text('<!doctype html><meta charset="utf-8">'+render_html(day,payload['quotes'],session,payload['facts'],payload['groups'],False,status,opinion=doc.get('opinion','')),encoding='utf-8')
    save_once(archive,doc)
    return 'FINAL SAVED'


def main():
    p=argparse.ArgumentParser();p.add_argument('--stage',choices=WINDOWS,required=True);p.add_argument('--local-store',type=Path);p.add_argument('--archive',type=Path);a=p.parse_args()
    import morning_note_v1 as m
    day=issue_for(a.stage,datetime.now(VN))
    if not schedule_check(a.stage,day,datetime.now(VN)):print('SKIP: non-trading day');return
    if a.local_store and a.archive is None:p.error('--local-store requires separate --archive')
    if a.local_store and a.archive.resolve()==(m.ROOT/'data'/'min_morning_note').resolve():p.error('Local rehearsal must not write public archive')
    store=Store(local=a.local_store) if a.local_store else r2_store()
    print(execute(a.stage,day,store,a.archive or m.ROOT/'data'/'min_morning_note',export_dir=os.environ.get('MIN_MN_EXPORT_DIR')))

if __name__=='__main__':main()
