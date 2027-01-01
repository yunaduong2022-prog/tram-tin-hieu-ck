"""Research editorial priority, not a stock recommendation or fact verification.
No invented numbers, automatic PDF approval, or writes to existing editions.
"""
from datetime import date, datetime, timedelta
import re
from urllib.parse import urlsplit
from morning_note_quality_v1j10g import fold, has, compatible

VERSION='V1J10H'
START=date(2026,12,31)
WEIGHTS={'impact':30,'growth':25,'materiality':20,'evidence':15,'freshness':10}
EVENTS={
    'results':(('loi nhuan','doanh thu','ket qua kinh doanh','lnst','lntt','bao cao tai chinh','bien loi nhuan'),30,20,20,'Theo dõi khả năng thực hiện kế hoạch và biên lợi nhuận.'),
    'project':(('du an','hop dong','backlog','cong suat','don hang','khoi cong','ban giao','ke hoach dau tu','tong muc dau tu','san luong'),25,25,20,'Theo dõi tiến độ, hiệu quả vốn và thời điểm ghi nhận doanh thu.'),
    'capital':(('co tuc','phat hanh','tang von','mua lai co phieu','thau tom','sap nhap','thoai von','m&a'),25,12,20,'Theo dõi dòng tiền, cơ cấu vốn và tác động trên mỗi cổ phần.'),
    'risk':(('mat kha nang thanh toan','no qua han','vi pham','dinh chi','huy niem yet','kiem toan ngoai tru','ban giai chap','khoi to','thua lo','phat hien sai pham','cham tra no','mat von'),30,5,20,'Theo dõi mức độ ảnh hưởng đến dòng tiền và rủi ro tài chính.'),
    'ownership':(('dang ky mua','dang ky ban','co dong lon','giao dich noi bo','khong hoan tat mua','khong hoan tat ban'),12,0,12,'Theo dõi kết quả giao dịch thực tế và thay đổi sở hữu.'),
    'administrative':(('giay moi','phuong thuc gui','tin nhan dien thoai','thay doi dia chi','thay doi dia diem hop','thay doi thong tin lien he','trieu tap dai hoi','trieu tap dhdcd'),0,0,2,''),
    'price':(('giam san','tang tran','bien dong gia','giai trinh gia'),5,0,5,''),
    'recommendation':(('khuyen nghi','co phieu dang chu y','co phieu nen mua','co phieu can quan tam'),5,0,5,''),
}
# Require units, not simply a year/date/number of meeting notices.
NUMBER=re.compile(r'(?<!\w)\d+(?:[.,]\d+)*\s*(?:%|ty(?:\s+dong)?|trieu(?:\s+(?:dong|co phieu|usd))?|nghin|usd|mw|gw|ha|co phieu)(?!\w)')
PERIOD=re.compile(r'\b(?:20\d{2}|quy\s*(?:[1-4]|iv|iii|ii|i)\b|q[1-4]\b|cung ky|nam truoc|ke hoach)')
QUALIFIERS=('du bao','du kien','uoc','ke hoach','muc tieu','ky vong','de xuat')


def active(cutoff):return cutoff.date()>=START


def event(row):
    title=fold(row.get('title',''));body=fold(str(row.get('summary',row.get('desc',''))).split(' Góc nhìn nghiên cứu: ',1)[0])
    # Explicit financial risk outranks ordinary results. Admin headlines may not
    # acquire priority through an unrelated financial paragraph or a quoted year.
    kinds=[k for k,(words,*_) in EVENTS.items() if has(title,words)]
    if 'risk' in kinds:return 'risk'
    for k in ('results','project','capital','ownership'):
        if k in kinds:return k
    for k in ('administrative','price','recommendation'):
        if k in kinds:
            if k=='price' and has(body,EVENTS['risk'][0]):return 'risk'
            return k
    # A generic issuer headline may still have substantive evidence in its lead.
    for k in ('risk','results','project','capital','ownership'):
        if has(body,EVENTS[k][0]):return k
    return 'other'


def source_tier(row):
    """Only a recognised domain establishes source class, never trust label alone."""
    from morning_note_research_v1j10i import publisher_tier
    return publisher_tier(row)


def evaluate(row,cutoff,*,hours=48):
    from morning_note_editorial_v1j import stamp
    k=event(row);title=str(row.get('title',''));summary=str(row.get('summary',row.get('desc','')))
    # Never score our own follow-up prompt as published evidence.
    body=fold(summary.split(' Góc nhìn nghiên cứu: ',1)[0]); dt=stamp(row.get('published_at',row.get('date')))
    within=bool(dt and cutoff-timedelta(hours=hours)<=dt<=cutoff)
    aligned=compatible(title,summary)
    _,impact,growth,materiality,question=EVENTS.get(k,((),0,0,0,''))
    evidence=5*bool(NUMBER.search(body))+4*bool(PERIOD.search(body))+4*bool(len(body.split())>=8 and aligned)+2*bool(row.get('source') and row.get('url',row.get('link')))
    fresh=round(10*max(0,1-(cutoff-dt).total_seconds()/(hours*3600))) if within else 0
    parts=dict(impact=impact,growth=growth,materiality=materiality,evidence=evidence,freshness=fresh)
    from morning_note_research_v1j10i import question as event_question
    question=event_question(row,question)
    reasons=[]
    if not within:reasons.append('outside_cutoff_or_window')
    if not aligned:reasons.append('headline_topic_mismatch')
    if not summary.strip() or len(body.split())<5:reasons.append('insufficient_context')
    if k in ('administrative','price','recommendation','other'):reasons.append('low_investment_value')
    if k=='ownership' and not NUMBER.search(body):reasons.append('missing_transaction_scale')
    # A result/project without numeric details may be material; prioritise a quantified
    # alternative rather than fabricating missing figures or refusing important risk.
    return dict(version=VERSION,event=k,score=sum(parts.values()),parts=parts,source_tier=source_tier(row),eligible=not reasons,reasons=reasons,question=question,assertion='forecast_or_plan' if has(fold(title+' '+summary),QUALIFIERS) else 'reported_or_unspecified')


def order(row,cutoff,*,hours=48):
    r=evaluate(row,cutoff,hours=hours)
    return (r['eligible'],r['score'],r['source_tier'],str(row.get('published_at',row.get('date',''))))


def annotate(row,cutoff,*,hours=48,add_note=False):
    """Attach editorial rationale, optionally append a labelled follow-up question.
    Only automatic cards request add_note; owner-approved or archived facts stay intact.
    """
    x=dict(row);quality=evaluate(x,cutoff,hours=hours)
    x['investment_research']=quality
    body=str(x.get('summary','')).strip();question=quality['question']
    if add_note and quality['eligible'] and question and body.endswith(('.', '!', '?')) and ' Góc nhìn nghiên cứu: ' not in body:
        note=' Góc nhìn nghiên cứu: '+question
        if len(body)+len(note)<=330:x['summary']=body+note
    return x


def selection_audit(groups,cutoff,*,pool=()):
    from morning_note_watch_v1j8 import watch_rows
    def entry(row,hours):
        return dict(symbol=row.get('symbol',''),title=row.get('title',''),url=row.get('url',''),**evaluate(row,cutoff,hours=hours))
    rows=list(groups.get('company',[]));watch=watch_rows(groups)
    from morning_note_v1i import news_hours
    company_hours=news_hours('company',cutoff)
    return dict(source='Investment Research V1J10H',state='editorial_priority_only',version=VERSION,
        company=[entry(r,company_hours) for r in rows],watch=[entry(r,720) for r in watch],
        candidate_pool=[entry(r,company_hours) for r in list(pool)[:100]],
        detail='Điểm giá trị biên tập, không phải điểm cổ phiếu; dữ liệu và nguồn vẫn cần xác minh.')


def main():
    import argparse,json
    from pathlib import Path
    from morning_note_twostage_v1j2 import Store,at,validate_stage
    from morning_note_sync_v1j4 import RevisionStore
    p=argparse.ArgumentParser(description='Read-only investment editorial audit for an existing draft')
    p.add_argument('--issue',type=date.fromisoformat,required=True);p.add_argument('--local-store',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    base=Store(local=args.local_store);doc=RevisionStore(base).get(args.issue,'morning');evening=RevisionStore(base).get(args.issue,'evening')
    if doc is None:raise SystemExit('No morning draft')
    payload=validate_stage(doc,'morning',args.issue,evening['sha256'] if evening else None)
    result=selection_audit(payload['groups'],at(doc['observed_at']))
    result.update(issue=str(args.issue),cutoff=doc['observed_at'],mode='read_only_existing_draft')
    args.out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
