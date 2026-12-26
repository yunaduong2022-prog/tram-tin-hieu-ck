"""One home for market-wide flow research; existing data/renderers unchanged."""
MARKET = 'Thị trường'
FOREIGN = 'Dòng tiền khối ngoại'
PROP = 'Dòng tiền tự doanh'
STOCK = 'Cổ phiếu'
OLD = ('Dòng tiền', 'Khối ngoại', 'Tự doanh')
OVERVIEW = 'Tổng quan khối ngoại'
ADVANCED = 'Xếp hạng dòng tiền chuyên sâu'
MODE = 'min3316_flow_mode'
OPEN = '_min3316_flow_open'


def migrate_route(state):
    """Call before nav widgets. Explicit pending route wins over old widget state."""
    pending = state.get('_nav_pending')
    current = (state.get('nav_main'), state.get('nav_sub'))
    target = pending if pending is not None else current
    if isinstance(target, (tuple, list)) and len(target) == 2 and target[0] == STOCK and target[1] in OLD:
        state['_nav_pending'] = (MARKET, FOREIGN)
        state[OPEN] = True
        if target[1] in ('Khối ngoại', 'Tự doanh'):
            state['min3160_source'] = target[1]
            state['min3160_rank_source'] = 'foreign' if target[1] == 'Khối ngoại' else 'proprietary'
    # A saved flow bookmark is restored by the original bookmark code before this.
    # Do not discard its filters or select another ticker.
    remembered = state.get('_nav275_last_pages', {})
    if isinstance(remembered, dict) and remembered.get(STOCK) in OLD:
        state['_nav275_last_pages'] = {**remembered, STOCK: 'Biểu đồ'}


def render_foreign_market(st, overview, advanced):
    """Only render one view; no long table until explicitly requested."""
    if st.session_state.pop(OPEN, False):
        st.session_state[MODE] = ADVANCED
    elif st.session_state.get(MODE) not in (OVERVIEW, ADVANCED):
        st.session_state[MODE] = OVERVIEW
    view = st.radio('Chế độ dòng tiền thị trường', [OVERVIEW, ADVANCED], horizontal=True,
                    key=MODE, label_visibility='collapsed')
    if view == ADVANCED:
        st.caption('Xếp hạng theo mã đủ dữ liệu cùng kỳ. Bộ lọc nâng cao và cấu hình đã lưu vẫn được giữ. Thiếu bản ghi không phải bằng 0; có thể chọn phiên lịch sử.')
        return advanced()
    return overview()


def proprietary_rank_link(st, goto):
    """The proprietary overview links to the same advanced renderer, not a copy."""
    if st.button('Xếp hạng dòng tiền chuyên sâu', key='min3316_prop_rank_link'):
        st.session_state[OPEN] = True
        st.session_state['min3160_source'] = 'Tự doanh'
        st.session_state['min3160_rank_source'] = 'proprietary'
        st.session_state['min3160_view'] = 'Xếp hạng dòng tiền'
        return goto(MARKET, FOREIGN)
