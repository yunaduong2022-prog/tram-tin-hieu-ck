"""V1J: conservative editorial ranking and review bundles, not a fact verifier.
No AI/API, no publishing from unreviewed research, no changes to EOD or archives.
"""
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
import argparse
import hashlib
import json
import re
import unicodedata

VN = timezone(timedelta(hours=7))
GROUPS = ('world', 'macro', 'company')
FLAG_LABELS = {'unreviewed':'chưa duyệt','unverified_source':'nguồn chưa xác minh',
 'invalid_or_future_report_date':'ngày báo cáo sai/chưa có','unknown_publication_time':'chưa rõ giờ công bố',
 'after_cutoff':'sau giờ chốt','outside_24h':'ngoài 24 giờ','reference_only':'chỉ tham khảo',
 'conflict':'chênh số liệu','unknown_assertion':'chưa rõ tính chất','missing_period':'thiếu kỳ so sánh',
 'needs_context':'thiếu ngữ cảnh','market_reference_not_eod':'không thay EOD','preserve_qualifier':'giữ tính chất ước tính/kế hoạch/nhận định'}
WEIGHTS = dict(impact=30, freshness=25, source=20, content=15, relevance=10)


def fold(value):
    return ''.join(c for c in unicodedata.normalize('NFKD', str(value or '').lower().replace('đ','d')) if not unicodedata.combining(c))


def stamp(value):
    try:
        at = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        return at.astimezone(VN) if at.tzinfo is not None else None
    except (TypeError, ValueError, OverflowError):
        return None


def report_day(value):
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None


def theme(row):
    t = fold(str(row.get('title','')) + ' ' + str(row.get('summary','')))
    # Corporate events stay distinct: dividend, results, long-term plan, share trading.
    for name, words in (
        ('dividend', ('co tuc',)), ('registration', ('dang ky mua','dang ky ban','khong hoan tat mua','khong hoan tat ban')),
        ('strategy', ('chien luoc dai han','muc tieu doanh thu','muc tieu chien luoc')),
        ('results', ('loi nhuan','doanh thu','ket qua kinh doanh','lntt','lnst','san luong')),
        ('vat', ('vat',)), ('public_investment', ('dau tu cong','giai ngan')),
        ('rates', ('lai suat','fed','ty gia','tin dung')),
        ('market', ('vn-index','chung khoan my','pho wall','dow jones','nasdaq','thanh khoan')),
        ('project', ('du an','hop dong','cong suat','khoi cong','ban giao')),
        ('capital', ('phat hanh','tang von','thau tom','m&a')),
        ('price', ('giam san','tang tran','bien dong gia')),
    ):
        if any(w in t for w in words):
            return name
    return 'other'


def group_for(row, report):
    if row.get('group') in ('world','macro','market','company'):
        return row['group']
    if row.get('symbol'): return 'company'
    if theme(row) == 'market': return 'market'
    if theme(row) in ('vat','public_investment','rates') or 'vat' in fold(report.get('title')): return 'macro'
    return 'research'


def period_for(row):
    facts = row.get('facts') if isinstance(row.get('facts'),dict) else {}
    period = row.get('period') or facts.get('period') or facts.get('year')
    return str(period or '')


def event_key(row, report):
    """Bundle related evidence for review, never concatenate or reconcile facts."""
    symbol = str(row.get('symbol') or '').upper()
    kind = theme(row)
    period = period_for(row)
    # One issuer + one fiscal period + results. Separate periods and events.
    if symbol and kind == 'results' and period:
        return f'company:{symbol}:results:{period}'
    # In this report multiple VAT rates and scenario calculations belong together;
    # keep each claim with its own assertion and evidence, not a single numeric fact.
    if 'vat' in fold(report.get('title')) and ('xang dau' in fold(report.get('title'))):
        return 'policy:vat-fuel:'+str(report.get('report_date'))
    # Multiple numbers from the same passage are one review task.
    anchor = str(row.get('evidence_sha256') or '')
    if not anchor:
        anchor = hashlib.sha256(json.dumps(row,ensure_ascii=False,sort_keys=True,default=str).encode()).hexdigest()
    return f'evidence:{report.get("url", "")}:{anchor}'


def score(row, group, cutoff, *, source_known=False, at=None, complete=True):
    """Transparent editorial priority, not a probability or reliability verdict."""
    kind = theme(row)
    impact = {'results':30,'public_investment':30,'vat':30,'rates':30,'market':26,
              'strategy':24,'project':24,'capital':23,'dividend':20,'registration':12,'price':8}.get(kind,12)
    freshness = 0
    if at and cutoff-timedelta(hours=24)<=at<=cutoff:
        freshness = round(25 * (1-(cutoff-at).total_seconds()/86400))
    content = (10 if complete else 0) + (5 if re.search(r'\d',str(row.get('summary',''))) and complete else 0)
    # Recognised provider gets provenance points, not an assertion of verified truth.
    provenance = 20 if source_known else 8
    relevance = 10 if group in ('company','macro','market') else 8 if group=='world' else 4
    parts = dict(impact=impact,freshness=freshness,source=provenance,content=content,relevance=relevance)
    return sum(parts.values()), parts


def review_queue(reports, cutoff):
    from morning_note_research_v1e import valid_url
    bundles=defaultdict(list); count=0; reasons=Counter()
    for report in reports:
        if not isinstance(report,dict): continue
        at=stamp(report.get('published_at') or report.get('listing_published_at'))
        updated=stamp(report.get('modified_at'))
        d=report_day(report.get('report_date'))
        source=str(report.get('source',''));url=str(report.get('url',''))
        known=valid_url(source,url)
        for key in ('research_candidates','editorial_candidates'):
            for row in report.get(key,[]):
                if not isinstance(row,dict):continue
                count+=1
                summary=str(row.get('summary','')); assertion=str(row.get('assertion','unspecified'))
                flags=['unreviewed'] # deliberately never authorize publication through this queue
                if not known:flags.append('unverified_source')
                if not d or d>cutoff.date():flags.append('invalid_or_future_report_date')
                if not at:flags.append('unknown_publication_time')
                elif at>cutoff or (updated and updated>cutoff):flags.append('after_cutoff')
                elif at<cutoff-timedelta(hours=24):flags.append('outside_24h')
                if d and d< (cutoff-timedelta(hours=24)).date() and 'outside_24h' not in flags:flags.append('outside_24h')
                if report.get('reference_only') or row.get('reference_only'):flags.append('reference_only')
                if row.get('conflict'):flags.append('conflict')
                if assertion=='unspecified':flags.append('unknown_assertion')
                if not period_for(row) and row.get('kind')=='numeric':flags.append('missing_period')
                complete=bool(summary.strip()) and 'can doc doan' not in fold(summary) and len(summary.split())>=8
                if not complete:flags.append('needs_context')
                if theme(row)=='market' and group_for(row,report)=='market':flags.append('market_reference_not_eod')
                if assertion in ('forecast','plan','proposal','opinion','preliminary'):flags.append('preserve_qualifier')
                group=group_for(row,report)
                points,parts=score(row,group,cutoff,source_known=known,at=at,complete=complete)
                item={**row,'source':source,'url':url,'report_date':str(report.get('report_date','')),
                      'published_at':at.isoformat() if at else None,'report_title':str(report.get('title','')),'group':group,'flags':flags,
                      'score':points,'score_parts':parts,'publishable':False}
                if group=='company':
                    from morning_note_investment_v1j10h import active,evaluate
                    if active(cutoff):
                        quality=evaluate(item,cutoff)
                        item['investment_research']=quality
                        item['score']=quality['score']
                        item['score_parts']=quality['parts']
                bundles[event_key(row,report)].append(item); reasons.update(flags)
    result=[]
    for event,items in bundles.items():
        items.sort(key=lambda x:('conflict' not in x['flags'],'outside_24h' not in x['flags'],'unknown_assertion' not in x['flags'],x['score'],x.get('kind')=='editorial',x['report_date'],str(x.get('title',''))),reverse=True)
        lead=items[0]
        title=lead.get('title','')
        if event.startswith('policy:vat-fuel:'):title='Đề xuất VAT xăng dầu và các kịch bản tác động'
        result.append(dict(event=event,title=title,group=lead['group'],score=lead['score'],
                           sources=sorted({x['source'] for x in items}),claims=items,
                           conflict=any('conflict' in x['flags'] for x in items),publishable=False))
    result.sort(key=lambda x:(not x['conflict'],any('outside_24h' not in c['flags'] for c in x['claims']), 'VPBankS Research' in x['sources'],x['score'],x['event']),reverse=True)
    return dict(version='v1j',cutoff=cutoff.isoformat(),candidate_count=count,event_count=len(result),
                publishable_count=0,flag_counts=dict(sorted(reasons.items())),events=result,
                policy='Review only. No automatic publication; bundled claims are not reconciled.')


def same_company_event(a,b):
    if not a.get('symbol') or a.get('symbol')!=b.get('symbol'):return False
    kind=theme(a)
    if kind!=theme(b) or kind not in ('results','dividend','strategy','registration'):return False
    # Require shared explicit period for results/strategy; different fiscal quarters remain separate.
    def periods(row):
        text=fold(str(row.get('title',''))+' '+str(row.get('summary','')))
        q=set(re.findall(r'\b(?:quy\s*|q)([1-4])(?:\s*/?\s*20\d{2})?\b',text))
        y=set(re.findall(r'\b20\d{2}\b',text))
        return q,y
    aq,ay=periods(a);bq,by=periods(b)
    if aq!=bq or (ay and by and ay!=by):return False
    # Same issuer/metric/year for results; other event types need a matching title or date.
    if kind=='results':return bool(ay and ay==by)
    return False


def merge_for_note(groups,research,cutoff,codes,manual=(),previous=()):
    """Select public draft items from RSS and owner-approved notes ONLY.
    `manual` is the output of existing manual_notes (approval + rights checks).
    Extracted research cannot bypass this boundary, even if it scores 100.
    Keep the existing presentation contract and strict 24h/previous issue filters.
    """
    from morning_note_v1i import fresh_rows,news_hours
    from morning_note_editor_v1h import clean_story,useful_summary,display_groups
    from morning_note_editor_v1c import duplicate
    from morning_note_research_v1e import valid_url
    from stock_news_v3184 import canonical_url
    pool={k:list(groups.get(k,[])) for k in GROUPS}
    # The caller supplies only validated owner-authored notes; do not promote research observations.
    for group,row in manual:
        if group not in pool or not valid_url(row.get('source'),row.get('url')):continue
        if group=='company' and row.get('symbol') not in codes:continue
        pool[group].append(row)
    ranked=[]
    for group,rows in pool.items():
        for row in fresh_rows(rows,cutoff,previous,hours=news_hours(group,cutoff)):
            x=clean_story(row)
            from morning_note_quality_v1j10g import compatible
            if not useful_summary(x) or not canonical_url(x.get('url')) or not compatible(x['title'],x['summary']):continue
            points,_=score(x,group,cutoff,source_known=valid_url(x.get('source'),x.get('url')),at=stamp(x.get('published_at')))
            from morning_note_quality_v1j10g import company_weight
            if group=='company':
                points+=company_weight(x)
                from morning_note_investment_v1j10h import active,evaluate,annotate
                if active(cutoff):
                    quality=evaluate(x,cutoff,hours=news_hours(group,cutoff))
                    if not quality['eligible']:continue
                    points=quality['score']*10+quality['source_tier']
                    x=annotate(x,cutoff,hours=news_hours(group,cutoff))
                    from morning_note_unified_v1j10j import active as unified_active
                    if unified_active(cutoff):x['mn_unified_company']=True
            ranked.append((points+(12 if x.get('source')=='VPBankS Research' else 0),group,x))
    ranked.sort(key=lambda z:(z[0],str(z[2].get('published_at','')),str(z[2].get('title',''))),reverse=True)
    out={k:[] for k in GROUPS}; seen=[]
    for _,group,row in ranked:
        from morning_note_unified_v1j10j import active as unified_active
        if len(out[group])>=(7 if group=='company' and unified_active(cutoff) else 4):continue
        if any(canonical_url(row['url'])==canonical_url(old['url']) or duplicate(row['title'],old['title']) or
               same_company_event(row,old) for old in seen):continue
        # Retain the established layout rules (exchange/gold/fund caps and lead ordering).
        trial={k:list(v) for k,v in out.items()};trial[group].append(row)
        shown=display_groups(trial)
        if sum(map(len,shown.values()))<=sum(map(len,out.values())):continue
        out[group].append(row);seen.append(row)
    return display_groups(out)


def main():
    p=argparse.ArgumentParser(description='Offline review audit; never publishes or modifies archives.')
    p.add_argument('--input',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();doc=json.loads(args.input.read_text(encoding='utf-8-sig'))
    from morning_note_twostage_v1j2 import cutoff as scheduled_cutoff
    day=date.fromisoformat(doc['note_day']);cutoff=scheduled_cutoff(day)
    result=review_queue(doc['reports'],cutoff)
    args.out.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    print('V1J REVIEW:',result['candidate_count'],'candidates /',result['event_count'],'bundles /',result['publishable_count'],'auto-publishable')
    print('FLAGS:',json.dumps(result['flag_counts'],ensure_ascii=False));print('REPORT SAVED:',args.out)


if __name__=='__main__':main()
