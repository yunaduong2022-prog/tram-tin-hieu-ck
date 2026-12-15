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


def render_stats(df, codes, fund_map, watch_codes, navigate, audit=None):
    import pandas as pd
    import streamlit as st
    import stock_tabs as old
    from stock_metadata_v3151 import UNKNOWN, filter_rows
    from stock_strength_v3152 import MODE_METRIC
    from stock_stats_v3153 import LABELS, build_metrics, liquid_codes
    # One compute on the entire research universe, before any filters.
    metrics, benchmark_ok = build_metrics(df, codes)
    meta = old._sector_exchange(codes, df['Ngày'].max() if not df.empty else None)
    rows = meta.to_dict('records')
    industries = sorted({g for r in rows for g in r['Nhóm ngành'] if g != UNKNOWN})
    exchanges = sorted({r['Sàn'] for r in rows if r['Sàn'] != UNKNOWN})
    industry_options = ['Tất cả'] + industries + ([UNKNOWN] if any(UNKNOWN in r['Nhóm ngành'] for r in rows) else [])
    exchange_options = ['Tất cả'] + exchanges + ([UNKNOWN] if any(r['Sàn']==UNKNOWN for r in rows) else [])
    for key, options in (('min315_industry',industry_options),('min315_exchange',exchange_options)):
        if st.session_state.get(key) not in options: st.session_state[key] = 'Tất cả'
    a,b,c,d = st.columns([1.4,1,1.2,1.2])
    industry = a.selectbox('Ngành', industry_options, key='min315_industry')
    exchange = b.selectbox('Sàn (ghi nhận)', exchange_options, key='min315_exchange')
    scope = c.selectbox('Phạm vi', ['Toàn bộ mã','Watchlist'], index=0, key='min315_scope')
    minimum = d.selectbox('GTGD TB20 ước tính', [0,1,5,10,20,50], format_func=lambda x:f'≥ {x} tỷ' if x else 'Tất cả', key='min3153_liq')
    filtered = filter_rows(rows, industry, exchange, watch_codes if scope == 'Watchlist' else None)
    liquid = set(liquid_codes([r['Mã'] for r in filtered],metrics,minimum))
    meta = pd.DataFrame([r for r in filtered if r['Mã'] in liquid], columns=meta.columns)
    selected = meta['Mã'].tolist()
    left,right = st.columns([1.3,1])
    mode = left.radio('Chế độ xem', STATS, horizontal=True, key='min315_stats_view')
    default = MODE_METRIC[mode]
    choices = [default] + [m for m in LABELS if m != default]
    metric = right.selectbox('Sắp xếp & xếp hạng', choices, format_func=LABELS.get, key='min3152_sort_'+default)
    n_scored = sum(metric in m for m in metrics.values())
    n_sector = sum(UNKNOWN not in r['Nhóm ngành'] for r in rows)
    n_exchange = sum(r['Sàn'] != UNKNOWN for r in rows)
    day = df['Ngày'].max() if not df.empty else None
    day_text = f'{day:%d/%m/%Y}' if day is not None and pd.notna(day) else '—'
    st.caption(f'EOD {day_text} · {len(selected)}/{len(rows)} mã phù hợp · {n_scored} mã đủ tiêu chí xếp hạng · Ngành {n_sector}/{len(rows)} · Sàn {n_exchange}/{len(rows)}')
    if not selected or df.empty:
        st.info('Không có mã phù hợp hoặc chưa có dữ liệu EOD.')
    else:
        old.market_table(mode, df, selected, metadata=meta, universe=codes, rank_metric=metric, precomputed=(metrics,benchmark_ok))
    with st.expander('Nguồn dữ liệu, độ phủ & phương pháp xếp hạng', expanded=False):
        from stock_stats_v3153 import PROFILES
        st.caption('Toàn bộ mã = rổ nghiên cứu có giá phiên mới nhất, không phải toàn bộ cổ phiếu niêm yết. Hạng tính trong bộ lọc; điểm percentile tính riêng từng chế độ trên toàn rổ đủ dữ liệu.')
        if audit is not None:
            labels={'research':'Trong rổ nghiên cứu','stale':'Không có giá phiên mới nhất','excluded':'Có giá mới nhưng ngoài rổ nghiên cứu','unloaded':'Không có trong dữ liệu đang nạp'}
            st.caption(f'Đối soát {sum(map(len,audit.values()))} mã trong nguồn lịch sử (không gồm chỉ số). Không suy diễn mã ngừng giao dịch hay hủy niêm yết.')
            st.dataframe(pd.DataFrame([{'Trạng thái':labels[k],'Số mã':len(v),'Danh sách':', '.join(v)} for k,v in audit.items()]),hide_index=True,use_container_width=True)
        st.caption('Ngành: nhóm MIN từ watchlist.GROUPS và data/xep_hang_nganh.csv; nhóm ICB: bổ sung từ danh mục SSI/Vnstock, không đồng nhất với nhóm MIN. Sàn theo ngày ghi nhận: dữ liệu SSI gần nhất, danh mục quan sát tối đa 30 ngày, hoặc giá giới hạn SSI lịch sử tối đa 60 ngày (chỉ tham khảo, không xác nhận sàn hiện tại). Không suy đoán khi thiếu.')
        st.dataframe(meta[['Mã','Ngành','Sàn','Ngày nguồn sàn','Nguồn sàn']], hide_index=True, use_container_width=True)
        st.caption('Trọng số: '+'; '.join(LABELS[k]+': '+', '.join(f'{a} {w}%' for a,w in v.items()) for k,v in PROFILES.items()))
        st.caption('RS20 là tỷ số hiệu suất so VN-Index; r5/21/63/126 là hiệu suất 5/21/63/126 phiên; x20 = KL/MA20; value20 = giá đóng cửa (nghìn đồng) × KL khớp lệnh / 1 triệu, TB20 tỷ đồng ước tính. Không phải GTGD thực tế. Khi lọc thanh khoản, mã thiếu dữ liệu không đạt lọc. Điểm mạnh không phải điểm mua; tránh mua đuổi.')
        st.caption('Màu tím/xanh lơ: trần/sàn theo nguồn giá hiện có; sàn có dấu * trong cột Sàn là ghi nhận lịch sử, không dùng để xác nhận giá trần/sàn. Gần đỉnh cần đủ 250 phiên.')
    if not selected or df.empty:return
    with st.expander('Chi tiết theo mã', expanded=False):
        code = _choose_code(st, selected, 'min315_stats_code')
        if code is None: return
        _open(st,code,navigate)
        hist = old._hist(df,code)
        if hist.empty: st.info('Chưa có lịch sử giá cho mã này.'); return
        if mode == 'Phạm vi giá' and hist['Ngày'].nunique()<250: st.warning('Phạm vi trên lịch sử đang có; chưa đủ 250 phiên.')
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
