"""V1I draft publication gates, fresh news selection and immutable archive backup."""
from datetime import datetime, timedelta, time
from pathlib import Path
import json
import os
import re


def previous_stories(roots, day, cutoff):
    from morning_note_v1 import read_json
    from stock_news_v3184 import date_value
    result=[]
    for root in roots:
        if root is None: continue
        for offset in range(1,4):
            d=day-timedelta(days=offset)
            for path in (Path(root)/f'{d}.json',Path(root)/'editorial_backfill_v1h3'/f'{d}.json'):
                doc=read_json(path)
                if doc.get('date')!=str(d): continue
                from morning_note_watch_v1j8 import watch_rows
                for k in ('world','macro','company','watch'):
                    for x in (watch_rows(doc) if k=='watch' else doc.get(k,[]) if isinstance(doc.get(k),list) else []):
                        if not isinstance(x,dict):continue
                        at=date_value(x.get('published_at'))
                        if at and at<=cutoff:result.append(x)
    return result


def watch_archive(roots,day,cutoff):
    """Previously stored point-in-time company/watch items; not daily news input."""
    from morning_note_v1 import read_json
    from morning_note_watch_v1j8 import watch_rows,extended_watch
    from morning_note_editorial_v1j import stamp
    from stock_news_v3184 import canonical_url
    if not extended_watch(cutoff):return []
    result=[];seen=set()
    for root in roots:
        if root is None:continue
        for offset in range(1,31):
            d=day-timedelta(days=offset)
            doc=read_json(Path(root)/f'{d}.json')
            observed=stamp(doc.get('cutoff'))
            if doc.get('schema')!=2 or doc.get('date')!=str(d) or observed is None or observed>cutoff:continue
            companies=doc.get('company');watch=doc.get('watch')
            for row in (companies if isinstance(companies,list) else [])+(watch_rows(doc) if isinstance(watch,list) else []):
                if not isinstance(row,dict):continue
                dt=stamp(row.get('published_at'));url=canonical_url(row.get('url'))
                if not dt or not cutoff-timedelta(days=30)<=dt<=observed or not url or url in seen or not row.get('source'):continue
                seen.add(url);result.append(row)
    return result


def is_repeat(row, previous):
    from stock_news_v3184 import canonical_url
    from morning_note_editor_v1c import duplicate,event_key,NUM
    from morning_note_v1 import fold
    title=str(row.get('title','')); body=str(row.get('summary',row.get('desc','')))
    url=canonical_url(row.get('url') or row.get('link'))
    for old in previous:
        if url and url==canonical_url(old.get('url') or old.get('link')):return True
        ot=str(old.get('title','')); ob=str(old.get('summary',''))
        if not duplicate(title,ot):continue
        # A broad daily market category is not a unique event across days.
        # Allow a distinct report with new explicit numbers, not just a new URL.
        if event_key(title)==event_key(ot)=='us_market_down':
            a=set(NUM.findall(title+' '+body)); b=set(NUM.findall(ot+' '+ob))
            if a-b and b-a and fold(body)!=fold(ob):continue
        return True
    return False


def news_hours(group, cutoff):
    from datetime import date
    if cutoff.date()<date(2026,12,31):return 24
    if group=='company' and cutoff.date()>=date(2027,1,1):return 168
    return {'world':24,'macro':48,'company':48,'watch':720}.get(group,24)


def fresh_rows(rows, cutoff, previous=(), *, raw=False, hours=24):
    from morning_note_v1 import fold
    out=[]
    for row in rows:
        if not isinstance(row,dict):continue
        value=row.get('date') if raw else row.get('published_at')
        try: at=datetime.fromisoformat(str(value).replace('Z','+00:00'))
        except (TypeError,ValueError):continue
        if at.tzinfo is None or not cutoff-timedelta(hours=hours)<=at<=cutoff:continue
        title=fold(str(row.get('title','')))
        if any(x in title for x in ('hanh trinh','cau chuyen doanh nhan','tu 50 bo tai lieu','chan dung ty phu')):continue
        if not is_repeat(row,previous):out.append(row)
    return out


def filter_groups(groups,cutoff,previous=()):
    from morning_note_editor_v1h import display_groups
    from morning_note_watch_v1j8 import preserve
    filtered={k:fresh_rows(groups.get(k,[]),cutoff,previous,hours=news_hours(k,cutoff)) for k in ('world','macro','company')}
    if 'watch' in groups:filtered['watch']=groups['watch']
    return preserve(groups,display_groups(filtered),cutoff)


def foreign_exact(session,root,*,allow_fetch=False,close=None):
    """Same date/scope and arithmetic, never sum partial individual-stock data."""
    from cafef_market_daily import load_summary,parse_foreign,fetch,FOREIGN,requested_day
    existing=load_summary(root,session).get('foreign')
    if existing and existing.get('detail_reconciled') is True:return existing
    if session is None:return existing or None
    from morning_note_sources_v1i1 import reference
    if not allow_fetch:return existing or reference(session,root,close=close)
    try:
        updated=parse_foreign(fetch(FOREIGN,{'TradeCenter':'HOSE','Date':requested_day(session)}),session)
        return updated if updated.get('detail_reconciled') is True or not existing else existing
    except Exception:return existing or reference(session,root,allow_fetch=True,close=close)


def with_foreign(facts,session,root,*,allow_fetch=False,close=None):
    from morning_note_v1 import fmt
    # Replace an unvalidated old record only with validated aggregate; retain a
    # provenance warning when the constituent detail is incomplete.
    result=[f for f in facts if f[0]!='Khối ngoại HOSE']
    row=foreign_exact(session,root,allow_fetch=allow_fetch,close=close)
    if row is not None:
        n=row['net'];result.append(('Khối ngoại HOSE',('+' if n>0 else '')+fmt(n/1e9,1)+' tỷ',str(row['source'])+(' · chi tiết chưa khớp tổng' if row.get('detail_reconciled') is not True else '')))
    if row is not None and 'trade_value' in row:
        from morning_note_v1 import fmt
        tv=fmt(row['trade_value']/1e9,1)+' tỷ'
        totals=[v for k,v,_ in result if k=='GT giao dịch HOSE']
        if not totals:
            result.append(('GT giao dịch HOSE',tv,'CafeF · tổng GT theo nguồn, không gán là khớp lệnh'))
        elif tv not in totals and not any(k=='Đối chiếu tổng GTGD' for k,_,_ in result):
            result.append(('Đối chiếu tổng GTGD',tv+' (CafeF) / '+totals[0]+' (nguồn cơ cấu); không ghép nguồn','CafeF'))
    return result


def with_liquidity(facts,session,close,*,allow_fetch=False):
    """Fallback exact-date CafeF history. No overwrite or mixing of components."""
    if session is None or not allow_fetch or any(k=='GT khớp lệnh HOSE' for k,_,_ in facts):return facts
    from hose_public_v3310 import history_result
    from min_hose_liquidity_v1h3 import parts,CAFE
    from morning_note_v1 import fmt
    try:
        day=str(session); params={'Symbol':'VNINDEX','StartDate':session.strftime('%m/%d/%Y'),'EndDate':session.strftime('%m/%d/%Y'),'PageIndex':1,'PageSize':20}
        row=history_result(params,{day:close},day).get(day)
        if not row or row.get('date')!=day or row.get('market')!='HOSE':return facts
        r=parts(row,CAFE,close)
        if not r or r['deal'] is None:return facts
    except Exception:return facts
    old=next((v for k,v,_ in facts if k=='GT giao dịch HOSE'),None)
    new=fmt(r['total'],1)+' tỷ'
    result=[f for f in facts if f[0]!='GT giao dịch HOSE']
    result.extend((k,fmt(r[key],1)+' tỷ',CAFE) for k,key in [('GT giao dịch HOSE','total'),('GT khớp lệnh HOSE','matched'),('GT thỏa thuận HOSE','deal')])
    result.append(('Tỷ trọng thỏa thuận',fmt(r['deal_share'],1)+'%',CAFE))
    if old and old!=new:result.append(('Đối chiếu tổng GTGD',old+' (nguồn cũ) / '+new+' (nguồn cơ cấu); không ghép nguồn','CafeF'))
    return result


def gate(day,cutoff,quotes,session,facts,groups,ok,total,now):
    from morning_note_archive_v1b import eligible
    errors=[]
    if not eligible(day,cutoff,quotes,session,groups,ok,total,now):errors.append('Phiên/chỉ số/RSS/chuyên mục chưa đủ hoặc chưa tới giờ chốt')
    for k in ('world','macro','company'):
        if len(fresh_rows(groups.get(k,[]),cutoff))!=len(groups.get(k,[])):errors.append('Tin ngoài cửa sổ 24 giờ: '+k)
    if not cutoff<=now<=cutoff+timedelta(minutes=45):errors.append('Ngoài cửa sổ tạo bản nháp theo giờ chốt')
    f={k:v for k,v,_ in facts}
    for k in ('Độ rộng HOSE','GT giao dịch HOSE','GT khớp lệnh HOSE','GT thỏa thuận HOSE','Khối ngoại HOSE','Tự doanh HOSE'):
        if k not in f:errors.append('Thiếu '+k)
    # Discrepancies remain visible; never silently mark the draft verified.
    if 'Đối chiếu tổng GTGD' in f:errors.append('Tổng GTGD chênh nguồn; cần đối soát')
    if any("chưa khớp tổng" in src for k,_,src in facts if k=='Khối ngoại HOSE'):errors.append('Khối ngoại tổng và chi tiết chưa khớp; cần kiểm tra')
    for k in ('GT giao dịch HOSE','GT khớp lệnh HOSE','GT thỏa thuận HOSE'):
        if k in f and not re.fullmatch(r'\d[\d.,]* tỷ',f[k]):errors.append('Sai định dạng '+k)
    if all(k in f and re.fullmatch(r'\d[\d.,]* tỷ',f[k]) for k in ('GT giao dịch HOSE','GT khớp lệnh HOSE','GT thỏa thuận HOSE')):
        a,b,c=(float(f[k][:-3].replace('.','').replace(',','.')) for k in ('GT giao dịch HOSE','GT khớp lệnh HOSE','GT thỏa thuận HOSE'))
        if abs(a-b-c)>.16:errors.append('Tổng không khớp cơ cấu')
    return errors


def backup_r2(path, *, s3=None, conf=None):
    """Optional immutable copy; never overwrite an existing date with new content."""
    from r2_bridge import config_from_mapping,client
    from botocore.exceptions import ClientError
    if conf is None:
        names={'account_id':'MIN_MN_R2_ACCOUNT_ID','bucket':'MIN_MN_R2_BUCKET','access_key_id':'MIN_MN_R2_ACCESS_KEY_ID','secret_access_key':'MIN_MN_R2_SECRET_ACCESS_KEY'}
        values={k:os.environ.get(v,'') for k,v in names.items()}
        if not any(values.values()):return 'disabled'
        values['prefix']=os.environ.get('MIN_MN_R2_PREFIX') or 'min-stock-data'
        conf=config_from_mapping({'market_sync':values})
    s3=s3 if s3 is not None else client(conf)
    path=Path(path); data=path.read_bytes(); key=conf['prefix']+'/morning-note/v1i/'+path.name
    try:s3.put_object(Bucket=conf['bucket'],Key=key,Body=data,ContentType='application/json',IfNoneMatch='*')
    except ClientError as exc:
        if exc.response.get('ResponseMetadata',{}).get('HTTPStatusCode')!=412:raise
        response=s3.get_object(Bucket=conf['bucket'],Key=key)
        with response['Body'] as body:old=body.read(len(data)+1)
        if old!=data:raise ValueError('R2 archive already exists with different content') from None
        return 'already stored'
    return 'stored'


def audit(day,root,*,fetch=False):
    from morning_note_v1 import load_index_frame,indices,market
    # day is the EOD session, not the issue date.
    quotes,session=indices(load_index_frame(None,root=root),day+timedelta(days=1))
    if session!=day:return {'requested_session':str(day),'session':str(session),'error':'Missing requested EOD; do not substitute'}
    facts=with_liquidity(market(session,quotes['VNINDEX']['price'],root),session,quotes['VNINDEX']['price'],allow_fetch=fetch)
    facts=with_foreign(facts,session,root,allow_fetch=fetch,close=quotes['VNINDEX']['price'])
    return {'requested_session':str(day),'session':str(session),'quotes':quotes,'facts':facts,'missing':[k for k in ('Độ rộng HOSE','GT giao dịch HOSE','GT khớp lệnh HOSE','GT thỏa thuận HOSE','Khối ngoại HOSE','Tự doanh HOSE') if not any(f[0]==k for f in facts)],'conflict':any(f[0]=='Đối chiếu tổng GTGD' for f in facts),'live_fetch_requested':fetch}


def main():
    import argparse
    from datetime import date
    from morning_note_v1 import ROOT
    p=argparse.ArgumentParser();p.add_argument('--day',type=date.fromisoformat,required=True);p.add_argument('--fetch',action='store_true');p.add_argument('--out',type=Path);a=p.parse_args()
    result=audit(a.day,ROOT/'data',fetch=a.fetch)
    text=json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)
    if a.out:a.out.write_text(text,encoding='utf8')
    print(text)
    if result.get('error'):raise SystemExit(1)


if __name__=='__main__':main()
