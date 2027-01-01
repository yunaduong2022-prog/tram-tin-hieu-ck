"""Direct issuer discovery + dated, editorially reviewed recovery for 2026-12-31 only.
Reviewed cards are not counted as automated verification. No live data or archive writes here.
"""
from datetime import datetime, timedelta
from urllib.parse import urlsplit, parse_qs
import base64, re
from copy import deepcopy


def issuer_profile(code):
    code=str(code).upper()
    if not re.fullmatch(r'[A-Z][A-Z0-9]{1,5}',code):return None
    return f'https://cafef.vn/du-lieu/{code.lower()}/thong-tin-chung.chn'


def unwrap_search_url(url):
    """Decode known Bing link wrappers locally, never follow arbitrary redirect URLs."""
    try:
        p=urlsplit(url)
        if p.scheme=='https' and p.hostname in ('www.bing.com','bing.com') and p.path in ('/ck/a','/aclick'):
            value=parse_qs(p.query).get('u',[''])[0]
            if value.startswith('a1'):
                raw=value[2:]
                return base64.urlsafe_b64decode(raw+'='*(-len(raw)%4)).decode('utf-8')
            if value.startswith('https://'):return value
    except (ValueError,UnicodeError):pass
    return url

# Independently reviewed public articles, with their visible Vietnam publication times.
# Restricted to the original selected draft; never used for other issue dates.
REVIEWED={
 'GVR':dict(title='GVR đặt mục tiêu lợi nhuận 2027 đạt 9.079 tỷ đồng',summary='GVR ước lợi nhuận trước thuế năm 2026 đạt 13.300 tỷ đồng; kế hoạch 2027 đặt lợi nhuận sau thuế 9.079 tỷ đồng, ưu tiên khu công nghiệp và năng lượng sạch.',published_at='2026-12-29T15:35:00+07:00',source='Tin nhanh chứng khoán',url='https://m.tinnhanhchungkhoan.vn/tap-doan-cao-su-viet-nam-gvr-dat-muc-tieu-loi-nhuan-sau-thue-nam-2027-dat-9079-ty-dong-post403998.amp'),
 'PVS':dict(title='PVS hướng tới doanh thu 60.000 tỷ đồng vào năm 2030',summary='PTSC đặt mục tiêu doanh thu hợp nhất 210.000–220.000 tỷ đồng giai đoạn 2026–2030; năng lượng mới và tái tạo dự kiến chiếm 20–30% doanh thu.',published_at='2026-12-29T06:58:00+07:00',source='Người Quan Sát',url='https://nguoiquansat.vn/don-nguon-viec-lon-nhat-lich-su-ptsc-pvs-tham-vong-cham-muc-doanh-thu-60-000-ty-dong-nam-335769.html'),
 'HDG':dict(title='HDG: MBS dự báo lợi nhuận quý IV giảm 28%',summary='MBS dự báo lợi nhuận sau thuế công ty mẹ quý IV/2026 đạt 205 tỷ đồng, giảm 28% cùng kỳ do thủy điện suy yếu; dư nợ vay giảm 12% từ đầu năm.',published_at='2026-12-24T16:16:00+07:00',source='Tin nhanh chứng khoán / MBS',url='https://www.tinnhanhchungkhoan.vn/loi-nhuan-doanh-nghiep-dien-phan-hoa-manh-trong-quy-iv2026-post403755.html'),
}


def fill_reviewed_watch(groups,values,cutoff,day,*,same):
    """Fill only missing owner-selected cards, never replace automatic or existing ones."""
    out=deepcopy(groups);filled=[]
    if str(day)!='2026-12-31' or cutoff.tzinfo is None:return out,filled
    seen=[r for k in ('world','macro','company') for r in out.get(k,[])]
    seen.extend(s['story'] for s in out.get('watch',[]) if s.get('story'))
    for slot in out.get('watch',[]):
        code=slot.get('symbol')
        if slot.get('story') or code not in values or code not in REVIEWED:continue
        story=dict(REVIEWED[code],symbol=code,watch_evidence='editorially_reviewed_recovery')
        at=datetime.fromisoformat(story['published_at'])
        if not cutoff-timedelta(days=30)<=at<=cutoff or any(same(story,r) for r in seen):continue
        slot['story']=story;seen.append(story);filled.append(code)
    return out,filled
