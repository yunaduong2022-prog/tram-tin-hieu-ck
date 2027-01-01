"""Investment-grade company selection and explicit historical editorial recovery.
Public source summaries, not primary-report verification or stock recommendations.
"""
from copy import deepcopy
from datetime import timedelta
from urllib.parse import urlsplit
import re

VERSION='V1J10I'
# The URL is the publisher, not the research house quoted by that publisher.
PRESS=('cafef.vn','vietstock.vn','vietnambiz.vn','tinnhanhchungkhoan.vn','vneconomy.vn','nguoiquansat.vn','bnews.vn','baodautu.vn','vnexpress.net','vietnamfinance.vn','tuoitre.vn')
OFFICIAL=('hsx.vn','hnx.vn','vsdc.vn','sbv.gov.vn','mof.gov.vn','nso.gov.vn')
RESEARCH=('vpbanks.com.vn','vietcap.com.vn','ssi.com.vn','mbs.com.vn','vndirect.com.vn','tcbs.com.vn','acbs.com.vn','bsc.com.vn','agriseco.com.vn')
CATEGORY_PAGES=('https://vietnambiz.vn/doanh-nghiep/ket-qua-kinh-doanh.htm','https://cafef.vn/doanh-nghiep.chn','https://www.tinnhanhchungkhoan.vn/doanh-nghiep/')

def publisher_tier(row):
    try:
        p=urlsplit(str(row.get('url') or row.get('link') or ''));h=p.hostname or ''
        if p.scheme!='https' or p.username or p.password or p.port not in (None,443):return 0
        def within(domains):return any(h==d or h.endswith('.'+d) for d in domains)
        if within(OFFICIAL):return 4
        if within(RESEARCH):return 3
        if within(PRESS):return 2
    except (ValueError,TypeError):pass
    return 0

def question(row,default=''):
    from morning_note_quality_v1j10g import fold,has
    t=fold(str(row.get('title',''))+' '+str(row.get('summary','')).split(' Góc nhìn nghiên cứu: ',1)[0])
    if has(t,('ure','phan bon','gia khi')):return 'Theo dõi giá urê, chi phí khí đầu vào và biên lợi nhuận.'
    if has(t,('co tuc',)) and has(t,('loi nhuan','ket qua kinh doanh','lnst','lntt')):return 'Theo dõi khả năng duy trì cổ tức và kế hoạch lợi nhuận.'
    if has(t,('khu cong nghiep','kcn','quy dat','dat cao su')):return 'Theo dõi pháp lý, bàn giao đất và thời điểm ghi nhận doanh thu.'
    if has(t,('thuy dien','san luong dien')):return 'Theo dõi sản lượng điện, thủy văn và biên lợi nhuận.'
    if has(t,('gia cuoc','doi tau','thue tau')):return 'Theo dõi giá cước, hiệu suất đội tàu và dòng tiền đầu tư.'
    if has(t,('du an','hop dong','backlog','ke hoach dau tu')):return 'Theo dõi tiến độ dự án, nguồn vốn và thời điểm ghi nhận doanh thu.'
    return default

def select_companies(pool,cutoff,*,watch=(),seen=(),previous=(),limit=4,hours=48):
    """Rank distinct issuers, only evidence-bearing material items. No quota filler."""
    from morning_note_investment_v1j10h import evaluate,NUMBER
    from morning_note_quality_v1j10g import fold
    from morning_note_watch_v1j8 import matches,same
    from morning_note_v1i import is_repeat
    from morning_note_editor_v1h import useful_summary
    from stock_news_v3184 import canonical_url
    ranked=[];audit=[]
    for row in pool:
        if not isinstance(row,dict):continue
        r=deepcopy(row);code=str(r.get('symbol') or '').upper();q=evaluate(r,cutoff,hours=hours);why=list(q['reasons'])
        if not re.fullmatch(r'[A-Z][A-Z0-9]{2,4}',code):why.append('missing_issuer')
        if any(matches(r,c) for c in watch):why.append('reserved_watch_issuer')
        if q['score']<70:why.append('below_research_threshold')
        if not publisher_tier(r):why.append('unrecognised_publisher')
        if not canonical_url(r.get('url')) or not r.get('source') or not useful_summary(r):why.append('missing_source_or_context')
        if not NUMBER.search(fold(str(r.get('summary','')).split(' Góc nhìn nghiên cứu: ',1)[0])) and q['event']!='risk':why.append('missing_quantified_evidence')
        if is_repeat(r,previous):why.append('previous_issue')
        q={**q,'version':VERSION,'source_tier':publisher_tier(r),'question':question(r,q['question']),'eligible':not why,'reasons':why}
        audit.append(dict(symbol=code,title=r.get('title'),url=r.get('url'),**q))
        if not why:r['investment_research']=q;ranked.append(r)
    ranked.sort(key=lambda r:(r['investment_research']['score'],r['investment_research']['source_tier'],r['published_at']),reverse=True)
    out=[];used=set();prior=list(seen)
    for r in ranked:
        if r['symbol'].upper() in used or any(same(r,x) for x in prior):continue
        # Clearly labelled research question, not an additional published fact.
        q=r['investment_research']['question'];body=r['summary']
        note=' Góc nhìn nghiên cứu: '+q
        if q and ' Góc nhìn nghiên cứu: ' not in body and body.endswith(('.', '!', '?')) and len(body)+len(note)<=330:
            r['summary']=body+note
        used.add(r['symbol'].upper());prior.append(r);out.append(r)
        if len(out)>=min(7,limit):break
    return out,audit

# Public, time-bounded editorial candidates, checked 01/01/2027; only the 31/12 issue.
REVIEWED=[
 dict(symbol='QNS',title='QNS ước lợi nhuận 2.193 tỷ đồng, cổ tức tiền mặt 10%',summary='QNS ước LNST 2026 đạt 2.193 tỷ đồng (+15%), kế hoạch 2027 là 1.680 tỷ đồng (-23%). Tạm ứng cổ tức tiền mặt 10%, GDKHQ 08/01/2027, thanh toán 19/01/2027.',source='Vietnambiz / Vietcap',url='https://vietnambiz.vn/duong-quang-ngai-uoc-lai-hon-2000-ty-dong-nam-2026-du-bao-loi-nhuan-suy-giam-nam-toi-2026122922492693.htm',published_at='2026-12-30T10:01:00+07:00',supporting_urls=['https://vsdc.vn/vi/ad/204430']),
 dict(symbol='DPM',title='DPM: kế hoạch doanh thu 21.000 tỷ đồng năm 2027',summary='DPM (phân bón Phú Mỹ) dự kiến doanh thu 2027 đạt 21.000 tỷ đồng (+2,4%) so với ước thực hiện 2026; LNST kế hoạch 802 tỷ đồng, giảm 44,5% so với kế hoạch 2026 đã điều chỉnh. Cổ tức dự kiến 12%.',source='CafeF',url='https://cafef.vn/ong-lon-phan-bon-dat-muc-tieu-doanh-thu-21000-ty-dong-nam-2027-san-xuat-gan-1-trieu-tan-ure-188261230125915108.chn',published_at='2026-12-30T12:59:00+07:00'),
 dict(symbol='PVT',title='PVT: ACBS dự báo lợi nhuận 2027 tăng 17%',summary='ACBS dự phóng LNST 2027 đạt 2.573 tỷ đồng (+17%) nhờ hợp đồng thuê tàu định hạn ở mức giá cao. LNST 9 tháng 2026 đạt 1.582 tỷ đồng (+61%); rủi ro là giá cước giảm nhanh hơn dự kiến.',source='ĐTCK / ACBS',url='https://www.tinnhanhchungkhoan.vn/co-phieu-can-quan-tam-ngay-3012-post404027.html',published_at='2026-12-29T17:36:00+07:00'),
 dict(symbol='IDC',title='IDC: dự án KCN mới tạo dư địa tăng trưởng từ 2027',summary='Theo Agriseco, IDC dự kiến khai thác 1.400 ha đất KCN mới từ 2027, gồm Tân Phước 1 (470 ha) và Vinh Quang (226 ha). Tiền mặt 7.044 tỷ đồng so với dư nợ vay 5.497 tỷ đồng.',source='ĐTCK / Agriseco',url='https://www.tinnhanhchungkhoan.vn/co-phieu-can-quan-tam-ngay-3112-post404089.html',published_at='2026-12-30T17:40:00+07:00'),
]

def repair_selected(groups,cutoff,day):
    from morning_note_watch_v1j8 import watched,watch_rows
    if str(day)!='2026-12-31' or str(cutoff.date())!=str(day) or cutoff.tzinfo is None:raise ValueError('Reviewed candidates restricted to 31/12/2026')
    out=deepcopy(groups);pool=list(groups.get('company',[]))+[{**r,'editorial_evidence':'V1J10I reviewed public article'} for r in REVIEWED]
    selected,audit=select_companies(pool,cutoff,watch=watched(groups),seen=list(groups.get('world',[]))+list(groups.get('macro',[]))+watch_rows(groups))
    if not selected:raise ValueError('No eligible replacement; original draft retained')
    out['company']=selected
    return out,dict(engine_version=VERSION,state='editorially_reviewed',candidate_pool=audit,selected=[r['symbol'] for r in selected],removed=[r.get('symbol') for r in groups.get('company',[]) if r.get('symbol') not in {x['symbol'] for x in selected}],automatic_discovery_verified=False)


def category_links(html,base):
    from morning_note_news_v1j10 import ListingLinks,url_kind
    from morning_note_quality_v1j10g import fold,has
    from urllib.parse import urljoin
    from stock_news_v3184 import canonical_url
    p=ListingLinks();p.feed(html);out=[]
    terms=('loi nhuan','doanh thu','co tuc','hop dong','du an','backlog','ket qua kinh doanh','tang von','cham tra no','ban giai chap','ke hoach')
    for href,label in p.links:
        if not href:continue
        u=canonical_url(urljoin(base,href)); text=fold(label+' '+urlsplit(u or '').path.replace('-',' '))
        if url_kind(u or '')=='article' and has(text,terms) and u not in out:out.append(u)
    return out[:12]
