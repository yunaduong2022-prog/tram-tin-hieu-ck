"""Read-only company news view. No new provider permissions or trading logic."""
from datetime import datetime, timedelta, timezone
from html import escape
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
import re
VN = timezone(timedelta(hours=7))
PERIODS = (7, 30, 90)


def canonical_url(value):
    try:
        p = urlsplit(str(value or '').strip())
        if p.scheme.lower() not in ('http','https') or not p.hostname or p.username or p.password:
            return ''
        query = [(k,v) for k,v in parse_qsl(p.query,keep_blank_values=True) if not k.lower().startswith('utm_') and k.lower() not in ('fbclid','gclid')]
        return urlunsplit((p.scheme.lower(),p.netloc.lower(),p.path,urlencode(sorted(query)),''))
    except (ValueError,TypeError):
        return ''


def date_value(value):
    if value is None:return None
    try:
        d = datetime.fromisoformat(str(value).replace('Z','+00:00'))
        return d.replace(tzinfo=VN) if d.tzinfo is None else d.astimezone(VN)
    except (TypeError,ValueError,OverflowError):return None


def select_news(items, days, now):
    if days not in PERIODS:raise ValueError('invalid news period')
    now = date_value(now)
    cutoff = now.date()-timedelta(days=days-1)
    rows=[]
    for item in items:
        title = str(item.get('title') or '').strip()
        link = canonical_url(item.get('link'))
        date = date_value(item.get('date'))
        if not title or title.lower()=='nan' or not link or date is None or not cutoff <= date.date() <= now.date() or date>now:continue
        rows.append(dict(title=title,link=link,date=date,source=str(item.get('source') or urlsplit(link).hostname)))
    seen_links=set();seen_titles=set();out=[]
    for item in sorted(rows,key=lambda x:x['date'],reverse=True):
        title=re.sub(r'[^\w]+',' ',item['title'].casefold()).strip()
        if item['link'] in seen_links or title in seen_titles:continue
        seen_links.add(item['link']);seen_titles.add(title);out.append(item)
    return out


def rss_for_symbol(items, code, name, provider):
    rx=provider.codes_regex([code]);names=provider.name_index({code:{'Tên công ty':name}},[code])
    return [x for x in items if code in provider.match_codes(x,rx,[code],names)]


def article_html(item):
    return ('<div style="padding:8px 0;border-bottom:1px solid var(--line,#8994a044)">'
            '<a href="'+escape(item['link'],quote=True)+'" target="_blank" rel="noopener noreferrer" style="color:var(--txt);font-weight:650;text-decoration:none">'+escape(item['title'])+'</a>'
            '<div style="font-size:12px;color:var(--muted)">'+item['date'].strftime('%d/%m/%Y %H:%M')+' · '+escape(item['source'])+'</div></div>')


def render(st, code, name):
    import news_feed as provider
    import os
    @st.cache_data(ttl=300,show_spinner=False)
    def rss_cached():
        return provider.fetch_feed_items()
    @st.cache_data(ttl=300,show_spinner=False)
    def symbol_cached(symbol):
        errors=[]
        # Respect the existing explicit remote permission. RSS remains the fallback.
        if os.environ.get('VNSTOCK_REMOTE_ALLOWED','0')!='1':return [],errors,'disabled'
        items=provider._vnstock_news(symbol,errors)
        return items,errors,'ok' if items else ('error' if errors else 'empty')
    code=str(code).strip().upper()
    with st.container(border=True,key='min3184_news_'+code):
        st.markdown('**Tin tức doanh nghiệp · '+code+'**')
        c1,c2=st.columns([4,1])
        with c1:
            days=st.radio('Khoảng thời gian',PERIODS,index=1,horizontal=True,format_func=lambda n:f'{n} ngày',key='min3184_news_period_'+code)
        with c2:
            if st.button('Làm mới',key='min3184_news_refresh_'+code):
                rss_cached.clear();symbol_cached.clear()
        now=datetime.now(VN)
        errors=[];rss_ok=0;rss_total=0;items=[];remote='disabled'
        try:
            raw,errs,rss_ok,rss_total=rss_cached();errors.extend(errs)
            items.extend(rss_for_symbol(raw,code,name,provider))
        except Exception as exc:
            errors.append('RSS: '+type(exc).__name__)
        try:
            raw,errs,remote=symbol_cached(code);errors.extend(errs);items.extend(raw)
        except Exception as exc:
            remote='error';errors.append('Nguồn theo mã: '+type(exc).__name__)
        rows=select_news(items,days,now)
        st.caption(f'{len(rows)} tin trong {days} ngày · RSS {rss_ok}/{rss_total} nguồn tải được · truy vấn {now:%d/%m/%Y %H:%M} (giờ VN). Nguồn RSS chỉ có phạm vi bài hiện được cung cấp, không phải kho lịch sử đầy đủ.')
        if errors:st.caption('Một số nguồn chưa truy cập được; kết quả có thể thiếu.')
        if not rows:
            if not rss_ok and remote not in ('ok','empty'):st.warning('Chưa lấy được dữ liệu tin tức. Không thể kết luận doanh nghiệp không có tin mới.')
            else:st.info('Chưa tìm thấy tin có ngày đăng và liên kết hợp lệ trong phạm vi nguồn đã tải.')
        else:
            for row in rows[:40]:st.html(article_html(row))
            if len(rows)>40:st.caption('Hiển thị 40 tin mới nhất trong kết quả đã tải.')
        if remote=='disabled':st.caption('Nguồn vnstock theo mã chưa được bật quyền truy cập; đang dùng RSS hiện có.')
