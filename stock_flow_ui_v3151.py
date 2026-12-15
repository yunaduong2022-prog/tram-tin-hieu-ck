"""Grouped flow display only. The source renderers own validation and calculations."""
import math


def signed_money(value):
    if value is None or not math.isfinite(value):
        return '—'
    return f'{value/1e9:+,.2f}'.replace(',', '_').replace('.', ',').replace('_', '.') + ' tỷ'


def window_net(values, n):
    if len(values) < n or any(v is None or not math.isfinite(v) for v in values[-n:]):
        return None
    return sum(values[-n:])


def render_grouped(st, q, all_flows, merged, code, source, table_fn, bar_fn, compare_fn):
    from stock_menu_v315 import flow_state
    values = all_flows['net_val'].tolist()
    summary = flow_state(values)
    color = 'green' if summary.startswith('Mua ròng') else 'red' if summary.startswith('Bán ròng') else 'orange'
    st.markdown(f':{color}[**{summary}**]')
    cols = st.columns(4)
    for col, label, val in zip(cols, ('Ròng gần nhất', 'Ròng 10 bản ghi', 'Ròng 20 bản ghi', f'Ròng kỳ xem ({len(q)})'),
                               (window_net(values, 1), window_net(values, 10), window_net(values, 20), window_net(q['net_val'].tolist(), len(q)))):
        col.caption(label)
        tone = 'green' if val is not None and val > 0 else 'red' if val is not None and val < 0 else 'gray'
        col.markdown(f':{tone}[**{signed_money(val)}**]')
    st.caption(f"{int(q.net_val.gt(0).sum())} ngày mua ròng · {int(q.net_val.lt(0).sum())} ngày bán ròng · {int(q.net_val.eq(0).sum())} ngày ròng bằng 0. Mốc 10/20 là số bản ghi mới nhất, không phải các phiên liên tiếp.")
    fig = bar_fn(merged)
    fig.update_traces(text=None, selector=dict(type='bar'))
    fig.update_layout(height=275, separators=',.', margin=dict(l=8,r=8,t=18,b=15))
    fig.update_xaxes(tickformat='%d/%m')
    st.plotly_chart(fig, use_container_width=True, key=f'min3151_{source}_bar_{code}_{len(q)}')
    with st.expander('Chi tiết giao dịch theo ngày', expanded=False):
        data = table_fn(merged)
        cfg = {c: st.column_config.NumberColumn(format='%.0f' if '(cp)' in c else '%.2f') for c in data.columns if c != 'Ngày'}
        st.dataframe(data, hide_index=True, use_container_width=True, height=min(410, 40+35*len(q)), column_config=cfg)
    with st.expander('So sánh giá EOD và giá trị ròng', expanded=False):
        comparison = compare_fn(merged)
        if comparison is not None:
            st.plotly_chart(comparison, use_container_width=True, key=f'min3151_{source}_cmp_{code}_{len(q)}')
        else:
            st.caption('Chưa đủ giá EOD khớp ngày để so sánh.')
    if q[['buy_val','sell_val']].isna().any().any():
        st.caption('Có ngày thiếu tổng mua/bán; không suy ra từ giá trị ròng.')
    st.caption('Đơn vị: tỷ đồng / cổ phiếu. —: thiếu dữ liệu, không phải 0.')
