"""Shared news navigation. Read existing RSS and validated event archives only."""
from datetime import datetime
from html import escape
from pathlib import Path
import re
import unicodedata

MAIN = 'Tin tức'
TABS = ('Điểm tin', 'Vĩ mô & Chính sách', 'Thị trường', 'Doanh nghiệp', 'Lịch sự kiện')
OLD = ('Tin tức', 'Tin tức & sự kiện', 'Tin & sự kiện')


def migrate_route(state):
    pending = state.get('_nav_pending')
    target = pending if pending is not None else (state.get('nav_main'), state.get('nav_sub'))
    if isinstance(target, (tuple, list)) and len(target) == 2 and target[0] == 'Cổ phiếu' and target[1] in OLD:
        state['_nav_pending'] = (MAIN, 'Doanh nghiệp')
    remembered = state.get('_nav275_last_pages', {})
    if isinstance(remembered, dict) and remembered.get('Cổ phiếu') in OLD:
        state['_nav275_last_pages'] = {**remembered, 'Cổ phiếu': 'Biểu đồ'}


def fold(value):
    return ''.join(c for c in unicodedata.normalize('NFKD', str(value or '').casefold().replace('đ','d')) if not unicodedata.combining(c))

KEYWORDS = {
    TABS[1]: ('lai suat', 'ty gia', 'tin dung', 'lam phat', 'ngan hang trung uong', 'dau tu cong', 'chinh sach tien te', 'fed', 'gdp', 'thue quan', 'kinh te vi mo', 'ngan sach'),
    TABS[2]: ('vn index', 'vn-index', 'chung khoan', 'thi truong co phieu', 'thanh khoan', 'khoi ngoai', 'tu doanh', 'chuyen san', 'nang hang', 'etf', 'hose', 'hnx', 'upcom'),
}


def matches(item, sub, query=''):
    value = fold(str(item.get('title') or '')+' '+str(item.get('desc') or ''))
    if query.strip() and fold(query.strip()) not in value:
        return False
    if sub == TABS[0]: return True
    return any(re.search(r'(?<!\w)'+re.escape(word)+r'(?!\w)', value) for word in KEYWORDS.get(sub, ()))


def rss_rows(items, sub, days, now, query=''):
    from stock_news_v3184 import select_news
    return select_news([x for x in items if isinstance(x, dict) and matches(x, sub, query)], days, now)


def event_rows(root, loader, asof, days, selected=''):
    """Use the same upstream validation/cancellation logic as individual stock pages."""
    root = Path(root)
    symbols = set()
    for folder in ('stock_events', 'stock_events_auto'):
        symbols.update(p.stem for p in (root/folder).glob('*.json') if re.fullmatch(r'[A-Z0-9]{1,12}', p.stem))
    if selected:
        symbols &= {selected}
    rows=[]; errors=[]
    for code in sorted(symbols):
        try:
            rows.extend({**r, 'symbol':code} for r in loader(code, root=root, asof=asof, days=days))
        except (OSError, ValueError, TypeError, KeyError):
            errors.append(code)
    return sorted(rows,key=lambda r:(r['start'],r['symbol'],r['title'])),len(symbols),errors


def render_calendar(st, codes):
    import stock_events_v3055 as events
    from stock_news_v3184 import canonical_url
    c1,c2=st.columns([1,2])
    with c1:
        days=st.radio('Thời gian tới', [7,30,90],index=1,horizontal=True,format_func=lambda n:f'{n} ngày',key='min33161_calendar_days')
    with c2:
        code=st.selectbox('Mã cổ phiếu', ['Tất cả']+sorted({str(x) for x in codes}),key='min33161_calendar_code')
    asof=events.today_vn()
    rows,n,errors=event_rows(events.R.ROOT,events.upcoming,asof,days,'' if code=='Tất cả' else code)
    st.caption(f'{len(rows)} sự kiện từ {n} mã có hồ sơ lịch hiện có · {asof:%d/%m/%Y} · {days} ngày tới. Không phải lịch đầy đủ toàn thị trường. Không tự tạo ngày BCTC dự kiến.')
    if errors:st.warning(f'{len(errors)} mã có hồ sơ chưa đọc được; kết quả có thể thiếu.')
    if not rows:
        st.info('Chưa có sự kiện hợp lệ trong kho hiện tại; không có nghĩa là doanh nghiệp không có sự kiện.')
    for r in rows[:100]:
        url=canonical_url(r.get('url'))
        status='Đã xác nhận' if r['status']=='confirmed' else 'Dự kiến / chưa xác nhận'
        label=f"{r['start']:%d/%m/%Y} · {r['symbol']} · {status} · {r['kind']}"
        title=escape(r['title'])
        link=f'<a href="{escape(url,quote=True)}" target="_blank" rel="noopener noreferrer" style="color:var(--txt);font-weight:650">{title}</a>' if url else title
        st.html(f'<div style="padding:10px 0;border-bottom:1px solid var(--line,#8994a044)"><div style="color:var(--muted);font-size:12px">{escape(label)}</div>{link}<div style="font-size:12px;color:var(--muted)">{escape(str(r.get("source","")))}</div></div>')
    if len(rows)>100:st.caption('Hiển thị 100 sự kiện đầu tiên; chọn mã hoặc rút ngắn kỳ xem.')


def render(st, sub, company_view, codes):
    from stock_news_v3184 import VN, article_html
    st.markdown('### Tin tức & Sự kiện')
    if sub == 'Doanh nghiệp':
        st.caption('Tin và sự kiện doanh nghiệp trên toàn thị trường, sử dụng bộ lọc hiện có.')
        return company_view()
    if sub == 'Lịch sự kiện':
        return render_calendar(st,codes)
    import news_feed as provider
    @st.cache_data(ttl=300,show_spinner=False)
    def rss_cached():return provider.fetch_feed_items()
    c1,c2,c3=st.columns([1.5,3,1])
    with c1:days=st.radio('Khoảng thời gian',[7,30,90],horizontal=True,format_func=lambda n:f'{n} ngày',key='min33161_period')
    with c2:query=st.text_input('Tìm tin',placeholder='Tên doanh nghiệp, ngành, từ khóa',key='min33161_query')
    with c3:
        if st.button('Làm mới',key='min33161_refresh'):rss_cached.clear()
    raw=[];errors=[];ok=total=0
    try:raw,errors,ok,total=rss_cached()
    except Exception as exc:errors=[type(exc).__name__]
    # Use the clock after acquisition; a newly published article can arrive during fetch.
    now=datetime.now(VN)
    rows=rss_rows(raw,sub,days,now,query)
    st.caption(f'{len(rows)} tin · RSS {ok}/{total} nguồn · truy vấn {now:%d/%m/%Y %H:%M} (giờ VN). Phạm vi tin do nguồn hiện cung cấp.')
    if sub!=TABS[0]:st.caption('Lọc theo từ khóa tiêu đề/mô tả; chưa phải phân tích tác động đã kiểm chứng.')
    if errors or not ok:st.warning('Nguồn tin chưa đầy đủ hoặc chưa truy cập được; kết quả có thể thiếu.')
    if not rows:st.info('Chưa tìm thấy tin phù hợp trong dữ liệu đã tải.')
    for row in rows[:40]:st.html(article_html(row))
    if len(rows)>40:st.caption('Hiển thị 40 tin mới nhất; dùng ô tìm tin để thu hẹp.')
