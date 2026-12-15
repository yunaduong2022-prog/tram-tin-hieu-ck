"""V3.1.5 grouped stock workspace. Existing engines remain the source of truth."""
import math
import re
import unicodedata

STATS = ('Biến động giá', 'Phạm vi giá', 'Thanh khoản')
FLOW = ('Khối ngoại', 'Tự doanh', 'Cả hai')
PERIODS = (5, 10, 20, 60)
CATEGORIES = {
    'Kết quả kinh doanh': ('ket qua kinh doanh','bao cao tai chinh','bctc','loi nhuan','doanh thu'),
    'Sự kiện doanh nghiệp': ('co tuc','dai hoi co dong','dhcd','phat hanh','chia thuong','ngay dang ky cuoi cung'),
    'Động lực tăng trưởng': ('du an','hop dong','mo rong','cong suat','dau tu moi'),
    'Rủi ro': ('xu phat','vi pham','rui ro','phap ly','no vay','khoi to','cham thanh toan'),
    'Báo cáo phân tích': ('bao cao phan tich','gia muc tieu','dinh gia','khuyen nghi'),
    'Vĩ mô & ngành': ('lai suat','ty gia','chinh sach','thue quan','tin dung','vi mo','nganh'),
}
NEWS_OPTIONS = ('Tất cả', *CATEGORIES, 'Khác / chưa phân loại')


def normalize_sub(sub, state):
    if sub in STATS:
        state['min315_stats_view'] = sub
        return 'Thống kê giao dịch'
    if sub in FLOW[:2]:
        state['min315_flow_view'] = sub
        return 'Dòng tiền'
    return {'Phân tích cổ phiếu':'Biểu đồ', 'Tin tức & sự kiện':'Tin tức'}.get(sub, sub)


def display_sub(sub):
    return {'Biểu đồ':'Phân tích cổ phiếu', 'Tin tức':'Tin tức & sự kiện'}.get(sub, sub)


def fold(value):
    return ''.join(c for c in unicodedata.normalize('NFD', str(value).casefold().replace('đ','d')) if not unicodedata.combining(c))


def news_matches(item, category):
    if category == 'Tất cả': return True
    title = fold(item.get('title',''))
    hits = {name for name, words in CATEGORIES.items() if any(re.search(r'(?<!\w)'+re.escape(w)+r'(?!\w)', title) for w in words)}
    return not hits if category == 'Khác / chưa phân loại' else category in hits


def period_length(requested, count):
    if requested not in PERIODS or count < 0: raise ValueError('Invalid flow window')
    return min(requested, count)


def flow_state(values):
    """Values chronological, 20 verified observations minimum. Missing != zero."""
    if len(values) < 20 or any(v is None or not math.isfinite(v) for v in values[-20:]): return 'Chưa đủ dữ liệu 20 phiên'
    last, recent, total = values[-1], sum(values[-10:]), sum(values[-20:])
    prev = total - recent
    if last > 0 and recent > 0 and total > 0:
        return 'Mua ròng đồng thuận' + (' · lực mua giảm so với 10 phiên trước' if recent < prev else '')
    if last < 0 and recent < 0 and total < 0:
        return 'Bán ròng đồng thuận' + (' · áp lực bán giảm so với 10 phiên trước' if recent > prev else '')
    if last == recent == total == 0: return 'Ròng bằng 0 ở cả ba khung'
    return 'Phân hóa giữa các khung 1/10/20 phiên'


def compare_flow(a, b, requested):
    # Rows are (date, net value), not rounded display values. Require the exact same dates.
    if a is None or b is None or len(a)!=requested or len(b)!=requested:
        return 'Chưa đủ dữ liệu hai nguồn để đối chiếu cùng kỳ.'
    if tuple(d for d,_ in a)!=tuple(d for d,_ in b):
        return 'Ngày có dữ liệu không trùng nhau; chưa thể kết luận đồng thuận.'
    if any(v is None or not math.isfinite(v) for _,v in (*a,*b)):
        return 'Thiếu giá trị ròng; chưa thể đối chiếu.'
    x,y=sum(v for _,v in a),sum(v for _,v in b)
    if x>0 and y>0: return 'Hai nguồn cùng mua ròng trên kỳ dữ liệu trùng nhau.'
    if x<0 and y<0: return 'Hai nguồn cùng bán ròng trên kỳ dữ liệu trùng nhau.'
    if x*y<0: return 'Hai nguồn phân hóa: một mua ròng, một bán ròng.'
    return 'Ít nhất một nguồn có tổng ròng bằng 0; không kết luận đồng thuận mua/bán.'


def preserve_controls(state):
    for key in ('min315_stats_view','min315_flow_view','min315_flow_period','min315_scope','min315_exchange','min315_industry','min315_news_category'):
        if key in state: state[key]=state[key]


def _choose_code(st, codes, key):
    codes = list(codes)
    if not codes: return None
    saved = st.session_state.get('selected_code')
    desired = saved if saved in codes else codes[0]
    if st.session_state.get(key) != desired: st.session_state[key] = desired
    def changed(): st.session_state['selected_code'] = st.session_state[key]
    code = st.selectbox('Mã cổ phiếu', codes, key=key, on_change=changed)
    st.session_state['selected_code'] = code
    return code


def _open(st, code, navigate, compact=False):
    if st.button('Xem phân tích' if compact else 'Mở phân tích cổ phiếu', key='min315_open_'+code):
        st.session_state['selected_code'] = code
        navigate('Cổ phiếu','Biểu đồ')


def render_stats(df, codes, fund_map, watch_codes, navigate):
    import pandas as pd
    import streamlit as st
    import stock_tabs as old
    st.caption('Ba góc nhìn chung dữ liệu EOD. Chọn bộ lọc, sau đó chọn chế độ xem.')
    from stock_metadata_v3151 import UNKNOWN, filter_rows
    meta = old._sector_exchange(codes, df['Ngày'].max() if not df.empty else None)
    rows = meta.to_dict('records')
    industries = sorted({g for r in rows for g in r['Nhóm ngành'] if g != UNKNOWN})
    exchanges = sorted({r['Sàn'] for r in rows if r['Sàn'] != UNKNOWN})
    industry_options = ['Tất cả'] + industries + ([UNKNOWN] if any(UNKNOWN in r['Nhóm ngành'] for r in rows) else [])
    exchange_options = ['Tất cả'] + exchanges + ([UNKNOWN] if any(r['Sàn']==UNKNOWN for r in rows) else [])
    for key, options in (('min315_industry',industry_options),('min315_exchange',exchange_options)):
        if st.session_state.get(key) not in options: st.session_state[key] = 'Tất cả'
    a,b,c = st.columns(3)
    industry = a.selectbox('Ngành', industry_options, key='min315_industry')
    exchange = b.selectbox('Sàn', exchange_options, key='min315_exchange')
    scope = c.selectbox('Phạm vi', ['Toàn bộ mã','Watchlist'], index=0, key='min315_scope')
    filtered = filter_rows(rows, industry, exchange, watch_codes if scope == 'Watchlist' else None)
    meta = pd.DataFrame(filtered, columns=meta.columns)
    selected = meta['Mã'].tolist()
    n_sector = sum(UNKNOWN not in r['Nhóm ngành'] for r in rows)
    n_exchange = sum(r['Sàn'] != UNKNOWN for r in rows)
    st.caption(f'Độ phủ toàn bộ rổ: ngành {n_sector}/{len(rows)} mã · sàn {n_exchange}/{len(rows)} mã. Mã có nhiều ngành được lọc theo từng nhóm.')
    with st.expander('Nguồn phân ngành & sàn', expanded=False):
        st.caption('Ngành: watchlist.GROUPS, cùng trang Ngành; loại nhóm VN30 và nhóm tập đoàn. Sàn: security_master.evidence theo ngày EOD; có thể là quan sát trước ngày EOD, không khẳng định trạng thái niêm yết hiện tại.')
        st.dataframe(meta[['Mã','Ngành','Sàn','Ngày nguồn sàn','Nguồn sàn']], hide_index=True, use_container_width=True)
    mode = st.radio('Chế độ xem', STATS, horizontal=True, key='min315_stats_view')
    if not selected or df.empty:
        st.info('Không có mã phù hợp hoặc chưa có dữ liệu EOD.'); return
    st.caption(f'{len(selected)} mã phù hợp · ngày dữ liệu gần nhất {df["Ngày"].max():%d/%m/%Y}')
    from stock_strength_v3152 import MODE_METRIC
    labels = {'strength':'Sức mạnh cao nhất', 'toHi':'Gần đỉnh 52 tuần nhất', 'x20':'KL/MA20 cao nhất'}
    default = MODE_METRIC[mode]
    choices = [default] + [m for m in labels if m != default]
    metric = st.selectbox('Sắp xếp & xếp hạng', choices, format_func=labels.get,
                          key='min3152_sort_'+default)
    old.market_table(mode, df, selected, metadata=meta, universe=codes, rank_metric=metric)
    if mode == 'Phạm vi giá':
        counts = df.groupby('Mã')['Ngày'].nunique()
        short = [f'{code} ({int(counts.get(code,0))}/250)' for code in selected if counts.get(code,0)<250]
        if short:
            with st.expander(f'Đỉnh/đáy 52 tuần: {len(short)} mã chưa đủ 250 phiên', expanded=True):
                st.caption('Các mã sau chỉ có phạm vi trên lịch sử hiện có, không phải đủ 52 tuần: '+', '.join(short))
    if mode == 'Thanh khoản': st.caption('GTGD TB = giá đóng cửa × khối lượng khớp lệnh, bình quân trên dữ liệu hiện có; là ước tính, không phải GTGD thực tế.')
    st.subheader('Chi tiết theo mã')
    code = _choose_code(st, selected, 'min315_stats_code')
    if code is None: return
    _open(st,code,navigate)
    hist = old._hist(df,code)
    if hist.empty: st.info('Chưa có lịch sử giá cho mã này.'); return
    if mode == 'Phạm vi giá' and hist['Ngày'].nunique()<250: st.warning('Phạm vi 52 tuần chỉ tính trên lịch sử đang có; chưa đủ 250 phiên.')
    old.TABS[mode](hist,code,old._fund(code,fund_map))
    st.caption('Dữ liệu phục vụ nghiên cứu, không phải khuyến nghị đầu tư.')


def render_flow(df, codes, fund_map, navigate):
    import streamlit as st
    if not len(codes): st.info('Chưa có danh sách mã.'); return
    if st.session_state.get('min315_flow_view') not in FLOW: st.session_state['min315_flow_view'] = 'Cả hai'
    a,b,c,d = st.columns([1.4,2.3,1.1,1.1], vertical_alignment='bottom')
    with a:
        code = _choose_code(st, codes, 'min315_flow_code')
    view=b.radio('Nguồn dòng tiền',FLOW,horizontal=True,key='min315_flow_view')
    requested=c.selectbox('Số phiên có dữ liệu', PERIODS,index=2,key='min315_flow_period',format_func=lambda n:f'{n} phiên')
    with d:
        _open(st,code,navigate,compact=True)
    st.caption('Mỗi nguồn có ngày cập nhật và độ phủ riêng. Số phiên là số ngày có bản ghi, có thể không liên tiếp. Không cộng hai nguồn hay điền 0 cho ngày thiếu.')
    foreign = proprietary = None
    if view in ('Khối ngoại','Cả hai'):
        from foreign_stock_tab import render
        foreign = render(df,codes,fund_map,selected_code=code,requested_period=requested)
    if view in ('Tự doanh','Cả hai'):
        from stock_proprietary_tab import render
        proprietary = render(df,codes,fund_map,selected_code=code,requested_period=requested)
    if view == 'Cả hai':
        st.markdown('**Đối chiếu hai nguồn**')
        st.info(compare_flow(foreign, proprietary, requested))
        st.caption('Đối chiếu trên các ngày có bản ghi trùng nhau; không hàm ý dự báo giá.')
    st.caption('Dữ liệu phục vụ nghiên cứu, không phải khuyến nghị đầu tư.')
