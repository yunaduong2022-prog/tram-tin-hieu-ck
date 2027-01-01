"""Dated editorial correction for 30 Dec 2026, not a historical archive rewrite.
Evidence checked against published HOSE trading summaries and contemporaneous news.
No automatic publication or promotion of research candidates.
"""
from datetime import date, datetime
from copy import deepcopy

ISSUE=date(2026,12,30)
SESSION=date(2026,12,29)
HOSE29='https://cafef.vn/du-lieu/hose-3052984/hose-diem-tin-giao-dich-ngay-29122026.chn'
HOSE28='https://dev-adtech.cafef.vn/du-lieu/hose-3052149/hose-diem-tin-giao-dich-ngay-28122026.chn'
FOREIGN='https://baohaiphong.vn/vn-index-tang-gan-15-diem-nho-luc-cau-nhom-co-phieu-von-hoa-lon-562194.html'
FOREIGN2='https://vietnambiz.vn/khoi-ngoai-mua-rong-hon-550-ty-dong-gom-manh-nhom-ngan-hang-20261229153749415.htm'
AP='https://apnews.com/article/wall-street-stocks-dow-nasdaq-a258be904578b15928e8122c9aebd531'
GOLD='https://uk.marketscreener.com/news/gold-falls-as-dollar-firms-traders-eye-fed-minutes-ce7959d8dd88f020'
HNX='https://vneconomy.vn/dong-tien-qua-yeu-co-phieu-hnx-chuyen-san-kho-thay-doi-cuc-dien-diem-so.htm'

def applicable(day,session,quotes,cutoff):
    from morning_note_v1 import num
    q=quotes.get('VNINDEX',{}); p=num(q.get('price'))
    return (day==ISSUE and str(session)==str(SESSION) and str(q.get('day'))==str(SESSION)
            and p is not None and abs(p-1571.66)<.005 and cutoff>=datetime.fromisoformat('2026-12-30T07:30:00+07:00'))

def is_profile(row):
    from morning_note_v1 import fold
    t=fold(str(row.get('title','')))
    return any(k in t for k in ('dominic scriven','tu 50 bo tai lieu','chan dung ty phu','hanh trinh doanh nhan','cau chuyen doanh nhan'))

def _story(title,summary,source,url,at):
    return dict(title=title,summary=summary,source=source,url=url,published_at=at,symbol='')

def revise(day,session,quotes,facts,groups,cutoff):
    """Return corrected copies only for the verified issue and matching EOD.
    HNX is explicit background retained from original issue, not a fresh event.
    The whole-exchange amounts use the same HOSE reporting table for both sessions.
    """
    if not applicable(day,session,quotes,cutoff):return quotes,facts,groups,False
    from morning_note_v1 import fmt,fold
    from morning_note_editor_v1h import display_groups,topic
    q=deepcopy(quotes)
    # AP confirms the precise closing levels for 29 Dec. Do not fill other dates.
    for code,close,prev in [('^DJI',50455.94,50481.92),('^GSPC',7393.40,7418.97),('^IXIC',24936.33,25090.63)]:
        q[code]=dict(price=close,points=close-prev,change=100*(close/prev-1),day=str(SESSION),source='AP / Nasdaq (29/12 và 28/12) · '+AP)
    keys={'GT giao dịch HOSE','GT khớp lệnh HOSE','GT thỏa thuận HOSE','Tỷ trọng thỏa thuận','Khớp lệnh so phiên trước','Khớp lệnh so TB20','Đối chiếu tổng GTGD','Khối ngoại HOSE','Khối ngoại toàn thị trường','Mã mua ròng nổi bật','Phạm vi GTGD đối chiếu'}
    f=[tuple(row) for row in facts if row[0] not in keys]
    matched,deal,total,prev=10297,4016,14313,10514
    assert matched+deal==total
    src='HOSE · Bảng giao dịch toàn thị trường (CafeF đăng lại) · '+HOSE29
    f.extend([('GT giao dịch HOSE','14.313 tỷ',src),('GT khớp lệnh HOSE','10.297 tỷ',src),('GT thỏa thuận HOSE','4.016 tỷ',src),('Tỷ trọng thỏa thuận',fmt(100*deal/total,1)+'%',src),('Khớp lệnh so phiên trước',fmt(100*(matched/prev-1),1)+'%',src+' · phiên so sánh '+HOSE28),('Khối ngoại HOSE','+557 tỷ',src),('Khối ngoại toàn thị trường','+554 tỷ','Báo Hải Phòng · '+FOREIGN+' · UPCoM -3 tỷ'),('Mã mua ròng nổi bật','TCB 112 tỷ, VCB 104 tỷ, SSI 71 tỷ','Báo Hải Phòng / VietnamBiz · '+FOREIGN+' · '+FOREIGN2),('Phạm vi GTGD đối chiếu','HOSE toàn thị trường 14.313 tỷ; thống kê VN-Index 14.232,02 tỷ; không ghép hai phạm vi.',src)])
    g={k:[deepcopy(x) for x in groups.get(k,[]) if isinstance(x,dict)] for k in ('world','macro','company')}
    # Replace the obsolete US close story and the profile with dated, independent news.
    wall=_story('Wall Street giảm phiên thứ hai liên tiếp','Phiên 29/12, Dow Jones giảm 0,05%, S&P 500 giảm 0,34% và Nasdaq giảm 0,61%. Cổ phiếu công nghệ lớn suy yếu, lợi suất trái phiếu Mỹ tăng.','AP / Nasdaq',AP,'2026-12-29T21:33:23+00:00')
    gold=_story('Giá vàng giảm hơn 1%, USD mạnh lên','Giá vàng giao ngay giảm 1,5% xuống 3.540,74 USD/oz trong phiên 29/12, khi USD và lợi suất trái phiếu Mỹ tăng. Nhà đầu tư chờ biên bản họp Fed.','Reuters (MarketScreener)',GOLD,'2026-12-29T17:24:00+00:00')
    g['world']=[wall,gold]+[x for x in g['world'] if topic(x,'world') not in ('wall','gold') and not is_profile(x)]
    for x in g['macro']:
        if x.get('url','').split('?')[0].rstrip('/')==HNX.rstrip('/') or ('hnx chuyen san' in fold(str(x.get('title',''))) and 'dong tien qua yeu' in fold(str(x.get('title','')))):
            x.update(title='Cổ phiếu HNX chuyển sàn, tác động chỉ số còn hạn chế',summary='Ngày 28/12, gần 300 cổ phiếu từ HNX bắt đầu được tính vào VN-Index. Vốn hóa nhóm này chỉ khoảng 5% so với HOSE nên mức độ tập trung của chỉ số thay đổi không lớn.',source='VnEconomy',url=HNX,published_at='2026-12-28T12:14:00+07:00')
    return q,f,display_groups(g),True
