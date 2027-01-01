"""Conservative headline-to-lead checks and dated corrections for one private draft.
No generated facts, guessed dates, or writes to the owner opinion store.
"""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import re
import unicodedata
from urllib.parse import urlsplit

VN = timezone(timedelta(hours=7))

def fold(text):
    return ''.join(c for c in unicodedata.normalize('NFKD', str(text or '').lower().replace('đ','d')) if not unicodedata.combining(c))

def has(text, terms):
    return any(re.search(r'(?<!\w)'+re.escape(t)+r'(?!\w)',text) for t in terms)

# Distinct subjects, not interchangeable just because both discuss money.
ANCHORS={
    'fdi':('fdi','von dau tu nuoc ngoai','dau tu truc tiep nuoc ngoai','von ngoai','von dau tu truc tiep nuoc ngoai'),
    'budget_revenue':('thu ngan sach','so thu ngan sach','thu nsnn'),
    'public_disbursement':('giai ngan dau tu cong','giai ngan von dau tu cong','giai ngan von cong'),
    'ftse':('ftse','ftse russell'), 'msci':('msci',),
}

def anchors(text):
    return {key for key,terms in ANCHORS.items() if has(fold(text),terms)}

def compatible(title, summary):
    """Reject obvious topic switches; unknown topics still need editorial review."""
    required=anchors(title)
    # A multi-topic title needs its distinct subjects, not a single generic number.
    return not required or required <= anchors(summary)

STOP=set('cua va cac trong cho voi khi tai nam nay se da duoc tu den mot nhung theo ve tren la co nhieu nhat them hon ve moi cung nay thi truong doanh nghiep cong ty dong ty trieu diem phan tram usd vnd'.split())

def tokens(value):
    return {x for x in re.findall(r'[a-z][a-z0-9]+',fold(value)) if x not in STOP}

def alignment(title, candidate, code=''):
    """Return a ranking tuple or None; topical evidence outranks numeric density."""
    if not compatible(title,candidate):return None
    a=tokens(title);b=tokens(candidate);common=a&b
    if a and not common and not anchors(title):
        # Issuer-specific sector article: the verified issuer is checked by caller.
        if not code:return None
    # Match substantive headline figures where possible; never invent them.
    nums=lambda text:set(re.findall(r'\d+(?:[.,]\d+)*\s*(?:%|ty|trieu|nghin|usd|diem)',fold(text)))
    return (len(anchors(title)&anchors(candidate)),len(nums(title)&nums(candidate)),len(common)/max(1,len(a)),len(common))

def company_weight(row):
    title=fold(row.get('title',''));body=fold(row.get('summary',row.get('desc','')))
    if has(title,('giay moi','thong bao hop','tin nhan dien thoai','thay doi dia chi','thay doi dia diem hop')) and not has(title,('loi nhuan','doanh thu','co tuc','hop dong','du an','tang von','phat hanh')):return -20
    if has(title,('loi nhuan','doanh thu','ket qua kinh doanh','hop dong','du an','san luong','co tuc','bao cao tai chinh')) and re.search(r'\d',body):return 15
    return 0

def domestic_upgrade(row):
    t=fold(row.get('title',''));b=fold(row.get('summary',row.get('desc','')))
    return has(t,('ftse','msci')) and has(t,('nang hang','von thu dong','von ngoai','dong von','viet nam')) and (has(t+' '+b,('viet nam','vn-index','vnindex','hose')))

def at(value):
    try:
        dt=datetime.fromisoformat(str(value).replace('Z','+00:00'))
        return dt.astimezone(VN) if dt.tzinfo is not None else None
    except (ValueError,TypeError):return None

def article_meta(row):
    if row.get('missing'):return ''
    dt=at(row.get('published_at'));source=str(row.get('source') or '').strip()
    # The Wall Street card is a market-data synthesis, not a dated news article.
    label=('Mốc tổng hợp ' if 'yahoo finance' in source.casefold() else '')+(dt.strftime('%d/%m/%Y') if dt else '')
    return ' · '.join(x for x in (label if dt else '',source,'Đã cập nhật trước đó' if row.get('watch_reused') else '') if x)

FDI='https://vnexpress.net/tp-hcm-thu-hut-gan-22-ty-usd-von-fdi-nam-2026-5161884.html'
BUDGET='https://vnexpress.net/thu-ngan-sach-lan-dau-vuot-3-trieu-ty-dong-5161586.html'
FTSE='https://vneconomy.vn/du-bao-von-thu-dong-ftse-giai-ngan-22-ty-usd-msci-dua-vao-theo-doi-nang-hang-trong-thang-62027.htm'
ASIA='https://bnews.vn/chung-khoan-chau-a-dien-bien-trai-chieu-truoc-cac-thong-tin-ve-ai-va-fed/469296.html'
GOLD='https://tuoitre.vn/gia-vang-hom-nay-31-12-vang-the-gioi-cham-day-5-tuan-sjc-giam-sau-100261231072316338.htm'
# Editorial summaries of the linked public originals, reviewed on 01/01/2027.
# FDI: retain already verified original draft timestamp, do not guess its hour.
CORRECTIONS={
    FDI:dict(summary='TP HCM dự kiến thu hút gần 22 tỷ USD vốn FDI năm 2026, gấp hai lần kế hoạch. Thành phố đã cấp chấp thuận hoặc giấy chứng nhận đầu tư cho 201 dự án, tổng vốn trên 21,8 tỷ USD; GRDP tăng 10,12%.',source='VnExpress'),
    BUDGET:dict(summary='Bộ Tài chính ước thu ngân sách năm 2026 đạt 3,134 triệu tỷ đồng, cao hơn dự toán 23,9% và tăng 18,3% so với năm 2025. Đây là lần đầu số thu vượt 3 triệu tỷ đồng.',source='VnExpress',published_at='2026-12-29T20:27:00+07:00'),
    FTSE:dict(summary='VNDIRECT ước vốn thụ động theo lộ trình FTSE khoảng 2,2 tỷ USD, với 90% dự kiến phân bổ năm 2027. Việt Nam được kỳ vọng vào danh sách theo dõi nâng hạng MSCI tháng 6/2027.',source='VnEconomy',published_at='2026-12-31T07:51:00+07:00'),
    ASIA:dict(summary='Phiên 30/12, Nikkei 225 tăng 0,5%, Shanghai Composite tăng 0,6%, Hang Seng tăng 1%, trong khi Kospi giảm 1,2%. Cổ phiếu công nghệ phân hóa trước triển vọng AI và chính sách Fed.',source='BNEWS',published_at='2026-12-30T15:57:00+07:00'),
}
GOLD_ROW=dict(title='Vàng thế giới chạm đáy 5 tuần',summary='Lúc 7h ngày 31/12, vàng giao ngay quanh 3.522 USD/ounce, giảm 0,81% trong 24 giờ. USD mạnh và triển vọng Fed tiếp tục tăng lãi suất gây sức ép lên kim loại quý.',source='Tuổi Trẻ',url=GOLD,published_at='2026-12-31T07:28:00+07:00',symbol='')

def url_id(url):
    p=urlsplit(str(url or ''));return (p.hostname or '').removeprefix('www.'),p.path.rstrip('/')

def repair_selected(groups,cutoff,day):
    """Only known existing stories for 31/12. No replacement of other issue dates.
    Preserve non-news data in caller; keep full watch list and company cards.
    """
    if str(day)!='2026-12-31' or cutoff.tzinfo is None or cutoff.astimezone(VN).date().isoformat()!=str(day):
        raise ValueError('Editorial corrections restricted to 2026-12-31')
    out=deepcopy(groups);changed=[];found=[];moved=False
    for key in ('world','macro','company'):
        for row in out.get(key,[]):
            for url,fix in CORRECTIONS.items():
                if url_id(row.get('url'))!=url_id(url):continue
                found.append(url)
                old_at=at(row.get('published_at'));new_at=at(fix.get('published_at',row.get('published_at')))
                if old_at is None or old_at>cutoff or new_at is None or new_at>cutoff or new_at<cutoff-timedelta(hours=48):
                    raise ValueError('Story outside original cutoff: '+url)
                if any(row.get(k)!=v for k,v in fix.items()):
                    row.update(fix);row['editorial_evidence']='V1J10G reviewed public source';changed.append(url)
    for row in list(out.get('world',[])):
        if url_id(row.get('url'))==url_id(FTSE):
            if len(out.get('macro',[]))>=4:raise ValueError('Macro section full; manual review required')
            out['world'].remove(row);out.setdefault('macro',[]).append(row);moved=True
    if moved and not any(url_id(x.get('url'))==url_id(GOLD) for k in ('world','macro','company') for x in out.get(k,[])):
        if cutoff-timedelta(hours=24)<=at(GOLD_ROW['published_at'])<=cutoff:
            out['world'].append({**GOLD_ROW,'editorial_evidence':'V1J10G reviewed public source'});changed.append(GOLD)
    if not found:raise ValueError('No matching reviewed source in selected draft')
    return out,{'corrected_urls':changed,'matched_urls':list(dict.fromkeys(found)),'reclassified_ftse':moved}
