"""Read-only upcoming calendar from manual and automatically validated primary notices."""
from datetime import date, datetime, timezone, timedelta
from pathlib import Path
import json
import research_data_v301 as R
from corporate_events_v30551 import article_url,read_state

KINDS={'dividend':'Cổ tức','record_date':'Ngày đăng ký cuối cùng','ex_date':'Giao dịch không hưởng quyền','meeting':'ĐHĐCĐ / họp cổ đông','earnings':'Công bố KQKD','rights':'Quyền mua / phát hành','project':'Dự án','other':'Sự kiện khác'}

def today_vn():
    return datetime.now(timezone(timedelta(hours=7))).date()

def upcoming(code,root=R.ROOT,asof=None,days=90):
    code=R.symbol(code); asof=asof or today_vn()
    if not 1<=days<=366:raise ValueError('Invalid horizon')
    path=Path(root)/'stock_events'/f'{code}.json'
    manual=[]
    if path.is_file():
        if path.stat().st_size>128000:raise ValueError('Event file too large')
        data=json.loads(path.read_text(encoding='utf-8-sig'))
        if not isinstance(data,dict) or data.get('symbol')!=code or not isinstance(data.get('events'),list):raise ValueError('Event symbol or schema mismatch')
        manual=data['events']
    auto=read_state(Path(root)/'stock_events_auto'/f'{code}.json',code)
    combined=[(r,False) for r in manual]+[(r,True) for r in auto['events']]
    holds=[h for h in auto['holds'] if h.get('symbol')==code and h.get('published','9999')<=asof.isoformat()]
    # Last dated notice wins for a stable event id; cancellation suppresses older versions.
    latest={};conflicts=set()
    for r,is_auto in combined:
        if not isinstance(r,dict) or r.get('symbol')!=code:continue
        if is_auto:
            if r.get('verified_fields') is not True or r.get('validation')!='official_schema' or r.get('source')!='VSDC' or not article_url(r.get('url','')):continue
        elif r.get('reviewed') is not True:continue
        if any((not h.get('record_date') or not r.get('record_date') or h['record_date']==r['record_date']) for h in holds):continue
        try: published=date.fromisoformat(r['published']); eid=R.clean(r['id'])
        except (ValueError,TypeError,KeyError):continue
        if not eid or published>asof or not R.source_url(r.get('url')) or not R.clean(r.get('source')):continue
        old=latest.get(eid)
        if old is None or published>old[0]:latest[eid]=(published,r);conflicts.discard(eid)
        elif published==old[0] and r!=old[1]:conflicts.add(eid)
    rows=[];seen=set()
    for eid,(published,r) in latest.items():
        if eid in conflicts or r.get('status') not in ('confirmed','tentative') or r.get('kind') not in KINDS:continue
        try: start=date.fromisoformat(r['start']);end=date.fromisoformat(r.get('end') or r['start'])
        except (ValueError,TypeError,KeyError):continue
        title=R.clean(r.get('title'));detail=R.clean(r.get('detail'))
        if not title or end<start or end<asof or start>asof+timedelta(days=days):continue
        key=(r['kind'],start,end,r.get('record_date') or '',r.get('url'))
        if any(x['kind']==KINDS[r['kind']] and x['start']==start and x['end']==end and x['url']==r['url'] for x in rows):continue
        if key in seen:continue
        seen.add(key);rows.append(dict(id=eid,start=start,end=end,title=title[:200],detail=detail[:400],kind=KINDS[r['kind']],status=r['status'],published=published,source=R.clean(r['source']),url=R.source_url(r['url']),auto=r.get('validation')=='official_schema'))
    return sorted(rows,key=lambda r:(max(r['start'],asof),r['end'],r['title']))

def render(code):
    import streamlit as st
    with st.container(border=True):
        st.markdown('**📅 Sự kiện sắp tới · '+R.symbol(code)+'**')
        st.caption('90 ngày tới · lịch công bố và lịch dự kiến có nguồn · giờ Việt Nam')
        try:
            state=read_state(R.ROOT/'stock_events_auto'/f'{R.symbol(code)}.json',R.symbol(code))
            if state['holds']:st.warning('Có thông báo điều chỉnh/hủy hoặc mâu thuẫn lịch; sự kiện liên quan được tạm ẩn để kiểm chứng.')
        except (OSError,ValueError,TypeError,KeyError):st.caption('Chưa đọc được trạng thái kiểm chứng lịch tự động.')
        try:rows=upcoming(code)
        except (OSError,ValueError,TypeError,KeyError) as exc:
            st.caption('Chưa đọc được lịch sự kiện: '+type(exc).__name__);return
        from earnings_calendar_v30551 import estimate
        predicted=[] if any(r['kind']==KINDS['earnings'] for r in rows) else estimate(code)
        if not rows:
            st.caption('Chưa có sự kiện sắp tới được xác minh trong kho. Không đồng nghĩa doanh nghiệp không có sự kiện.')
        def show(r):
            start=r['start'].strftime('%d/%m/%Y');end=r['end'].strftime('%d/%m/%Y')
            when=start if start==end else start+' – '+end
            st.text(when+' · '+r['kind']+' · '+r['title'])
            st.caption(('Đã công bố' if r['status']=='confirmed' else 'Dự kiến theo nguồn')+(' · Đối chiếu tự động VSDC' if r.get('auto') else '')+' · '+r['detail']+' · '+r['source']+' '+r['published'].strftime('%d/%m/%Y'))
            st.link_button('Thông báo gốc · '+r['title'],r['url'])
        for r in rows[:3]:show(r)
        if len(rows)>3:
            with st.expander(f'Xem thêm {len(rows)-3} sự kiện'):
                for r in rows[3:]:show(r)
        for r in predicted:
            st.text(r['date'].strftime('%d/%m/%Y')+f' · Dự kiến công bố KQKD Q{r["quarter"]}/{r["year"]}')
            st.caption('ƯỚC TÍNH · trung vị độ trễ sau cuối quý từ các công bố cùng quý đã xác minh; có thể sớm/muộn hơn.')
            for b in r['basis']:st.link_button('Công bố lịch sử '+b['date'].isoformat(),b['url'])
        if not predicted and not any(r['kind']==KINDS['earnings'] for r in rows):st.caption('Chưa đủ dữ liệu ngày công bố KQKD lịch sử đã xác minh để ước tính.')
        st.caption('Ngày đăng ký cuối cùng, ngày không hưởng quyền và ngày thanh toán là các mốc khác nhau. Kiểm tra thông báo mới trước khi sử dụng.')
