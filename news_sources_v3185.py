"""Public article metadata and opt-in local licensed exports. Never guesses document URLs."""
from datetime import datetime,timedelta
from pathlib import Path
from html import escape,unescape
import json,os,re,unicodedata
from stock_news_v3184 import canonical_url,date_value,VN,select_news

SEED=Path(__file__).with_name('research_phr_snapshot')/'news_public_v3185.json'

def fold(s):
    return ''.join(c for c in unicodedata.normalize('NFKD',str(s).casefold().replace('đ','d')) if not unicodedata.combining(c))

def matches(item,code,name):
    # Codes are uppercase to reduce common-word collisions; names tolerate accents.
    title=str(item.get('title') or '');desc=str(item.get('desc') or '')
    text=unescape(title+' '+desc)
    if code=='CEO':
        if re.search(r'(?i:cổ phiếu|mã|cp)\s+CEO|\(CEO\)|(?:HOSE|HNX|UPCOM)\s*:\s*CEO',text):return True
    elif re.search(r'(?<![A-Za-z0-9])'+re.escape(code)+r'(?![A-Za-z0-9])',text):return True
    alias=fold(name).strip()
    alias=re.sub(r'^(?:(?:cong ty co phan|cong ty cp|ctcp|tong cong ty co phan|ngan hang thuong mai co phan|tap doan)\s+)+','',alias)
    return len(alias)>=6 and bool(re.search(r'(?<!\w)'+re.escape(alias)+r'(?!\w)',fold(text)))


def category(row):
    if row.get('category'):return str(row['category'])[:80]
    t=fold(row.get('title',''))
    for label,terms in [('Cổ tức & quyền cổ đông',('co tuc','dang ky cuoi cung','dhdcd','dai hoi dong co dong')),('Kết quả kinh doanh',('loi nhuan','ket qua kinh doanh','bao cao tai chinh','doanh thu')),('Dự án & kinh doanh',('du an','khu cong nghiep','chuyen doi dat')),('Công bố thông tin',('cong bo thong tin','nghi quyet','thong bao'))]:
        if any(k in t for k in terms):return label
    return 'Tin liên quan'


def validated_export(path,code,now):
    if not path.is_file():return [],'chưa có'
    if path.stat().st_size>2_000_000:raise ValueError('file too large')
    obj=json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(obj,dict) or obj.get('symbol')!=code or not isinstance(obj.get('items'),list):raise ValueError('wrong symbol/schema')
    stamp=date_value(obj.get('retrieved_at'))
    if stamp is None or stamp>now:raise ValueError('invalid retrieval timestamp')
    rows=[]
    for x in obj['items'][:1000]:
        if not isinstance(x,dict):continue
        d=date_value(x.get('date')); link=canonical_url(x.get('link'));title=str(x.get('title') or '').strip()
        if not d or d>stamp or not title or not link:continue
        rows.append(dict(title=title[:500],date=d,link=link,source=str(x.get('source') or 'Nguồn nhập')[:120],category=category(x),desc=str(x.get('desc') or '')[:400],snapshot=True))
    return rows,stamp.strftime('%d/%m/%Y') if len(str(obj.get('retrieved_at'))) == 10 else stamp.strftime('%d/%m/%Y %H:%M')


def enrich(items,days,now):
    # Use the previous tested window and dedup policy; retain description/source provenance.
    rows=select_news(items,days,now)
    lookup={}
    for x in items:
        link=canonical_url(x.get('link')); d=date_value(x.get('date'))
        if link and d and d<=now and str(x.get('title') or '').strip() and (link not in lookup or d>lookup[link][0]):lookup[link]=(d,x)
    for row in rows:
        x=lookup[row['link']][1]
        row.update(category=category(x),desc=str(x.get('desc') or '')[:400],snapshot=bool(x.get('snapshot')))
    return rows


def local_sources(code,now):
    rows=[];states=[]
    if code=='PHR':
        try:
            r,stamp=validated_export(SEED,code,now);rows+=r;states.append('Danh mục link báo chí PHR (lưu trữ): '+stamp)
        except (OSError,ValueError,TypeError):states.append('Danh mục link PHR không đọc được')
    directory=os.environ.get('MIN_STOCK_NEWS_DIR','').strip()
    if directory and re.fullmatch(r'[A-Z0-9]{1,12}',code):
        try:
            r,stamp=validated_export(Path(directory)/f'{code}.json',code,now);rows+=r;states.append('Nguồn nhập riêng: '+stamp)
        except (OSError,ValueError,TypeError):states.append('Nguồn nhập riêng sai cấu trúc hoặc chưa đọc được')
    return rows,states


def render_article(row):
    from stock_news_v3184 import article_html
    label=escape(row['category'])+(' · lưu trữ' if row['snapshot'] else '')
    base=article_html(row)
    desc=escape(re.sub(r'<[^>]*>',' ',unescape(row['desc'])).strip())
    return base[:-6]+f'<div style="font-size:12px;color:var(--muted);margin-top:3px">{label}</div>'+ (f'<div style="font-size:13px;line-height:1.45">{desc}</div>' if desc else '')+'</div>'


def render(st,code,name):
    import news_feed as provider
    code=str(code).strip().upper()
    allowed=os.environ.get('VNSTOCK_REMOTE_ALLOWED','0')=='1'
    @st.cache_data(ttl=300,show_spinner=False)
    def rss_cached():return provider.fetch_feed_items()
    @st.cache_data(ttl=300,show_spinner=False)
    def symbol_cached(symbol,enabled):
        errors=[]
        if not enabled:return [],errors,'chưa cấp quyền'
        items=provider._vnstock_news(symbol,errors)
        return items,errors,'đã tải' if items else 'lỗi hoặc chưa có tin'
    with st.container(border=True,key='min3185_news_'+code):
        st.markdown('**Tin tức doanh nghiệp · '+code+'**')
        c1,c2=st.columns([5,1])
        with c1:days=st.radio('Khoảng thời gian',(7,30,90),index=1,horizontal=True,format_func=lambda n:f'{n} ngày',key='min3185_news_period_'+code,label_visibility='collapsed')
        with c2:
            if st.button('Làm mới',key='min3185_news_refresh_'+code):rss_cached.clear();symbol_cached.clear()
        now=datetime.now(VN);errors=[];ok=total=0;items,states=local_sources(code,now)
        try:
            raw,errs,ok,total=rss_cached();errors+=errs;items.extend(x for x in raw if matches(x,code,name))
        except Exception as exc:errors.append(type(exc).__name__)
        try:
            raw,errs,remote=symbol_cached(code,allowed);errors+=errs;items.extend(raw)
        except Exception as exc:remote='lỗi';errors.append(type(exc).__name__)
        # Session history is per ticker, bounded and never committed to Git.
        key='min3185_news_history_'+code
        previous=st.session_state.get(key,[])
        valid=enrich(items+previous,90,now)[:300]
        st.session_state[key]=valid
        rows=enrich(valid,days,now)
        st.caption(f'{len(rows)} tin trong {days} ngày · RSS {ok}/{total} nguồn · vnstock theo mã: {remote} · truy vấn {now:%d/%m/%Y %H:%M} (giờ VN).')
        for state in states:st.caption(state)
        st.caption('WiData qua ChatGPT không phải API trực tiếp trên Streamlit. Kho link lưu trữ không tự cập nhật; bài báo gắn mã có thể chỉ nhắc mã trong thân bài. Cache phiên làm việc không bảo đảm lịch sử đầy đủ.')
        if errors:st.warning('Một số nguồn chưa truy cập được; kết quả có thể thiếu.')
        if not rows:st.info('Chưa tìm thấy tin có ngày đăng và liên kết hợp lệ trong các nguồn đã tải; không kết luận doanh nghiệp không có tin.')
        else:
            labels=['Tất cả']+sorted({x['category'] for x in rows})
            selected=st.selectbox('Loại tin',labels,key='min3185_news_type_'+code)
            shown=[r for r in rows if selected=='Tất cả' or r['category']==selected]
            for row in shown[:40]:st.html(render_article(row))
            if len(shown)>40:st.caption('Hiển thị 40 tin mới nhất.')
        if code=='PHR':
            with st.expander('Công bố thông tin HOSE · metadata lưu trữ'):
                st.caption('WiData · tra cứu 18/12/2026; chưa có liên kết tài liệu gốc. Không phải lịch sự kiện tương lai.')
                for d,t in [('04/12/2026','Thông báo công văn của UBCKNN về hồ sơ thông báo tỷ lệ SHNN tối đa của PHR'),('25/11/2026','Giấy chứng nhận đăng ký doanh nghiệp thay đổi lần thứ 9 và bổ sung ngành, nghề kinh doanh')]:
                    dt=datetime.strptime(d,'%d/%m/%Y').date()
                    if now.date()-timedelta(days=days-1)<=dt<=now.date():st.markdown('**'+d+' · HOSE** — '+t)
