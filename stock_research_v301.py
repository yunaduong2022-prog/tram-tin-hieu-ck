"""Research workspace under existing stock chart; Streamlit native theme widgets."""
from __future__ import annotations
from datetime import date
import streamlit as st
import research_data_v301 as R


def fmt(v):
    return '—' if v is None else f'{v:,.2f}'.rstrip('0').rstrip('.').translate(str.maketrans(',.','.,'))


def source_line(block):
    st.caption(f"{block['file']} · Kỳ: {block['period'] or 'chưa xác định'} · Cập nhật/công bố: {block['updated'] or 'chưa có'}")
    if block['source']: st.caption('Nguồn ghi trong kho: '+block['source'])
    if block['caution']: st.caption(block['caution'])


def metrics(values, limit=4):
    if not values: return
    items=list(values.items())
    for i in range(0,len(items),limit):
        chunk=items[i:i+limit]
        for col,(key,val) in zip(st.columns(len(chunk)),chunk):
            col.metric(key,fmt(val))


def evidence(items, empty):
    if not items: st.caption(empty); return
    for r in items:
        st.text(r['text'])
        st.caption(r['source']+' · '+r['date'])
        st.link_button('Nguồn · '+r['text'][:55]+'…',r['url'])


def load_evidence(code):
    try:
        from research_publish_v3055 import saved_notes
        notes,recovered=saved_notes(code)
        if recovered: st.warning('Khôi phục nội dung đã duyệt từ bản lưu: '+', '.join(recovered))
        return notes
    except (OSError,ValueError,TypeError) as exc:
        st.warning('Hồ sơ có lỗi định dạng hoặc chưa hợp lệ: '+type(exc).__name__)
        return {k:[] for k in ('profile','thesis','risks','catalysts','targets')}


def render(code, groups, meta=None, eod_price_vnd=None, eod_date=None, *, section=None, valuation_note=None):
    """Only active section reads its data. No OHLCV, no writes, no calls to vendor."""
    code=R.symbol(code)
    st.markdown('### Hồ sơ nghiên cứu doanh nghiệp')
    st.caption('Stock Research Intelligence · V3.0.5.5.2 · dữ liệu lưu sẵn, chỉ đọc mã đang xem')
    p=R.profile(code)
    label,_=R.peer_group(code,groups)
    st.markdown(f'**{code} · {p["name"]}**')
    st.caption(' · '.join(x for x in (label,p['exchange']) if x))
    # radio is conditional rendering, unlike Streamlit tabs executing every branch.
    if section is None:
        section=st.radio('Nội dung nghiên cứu', ['Tổng quan','Kết quả kinh doanh','Luận điểm & rủi ro','Định giá','So sánh ngành','Sự kiện & nguồn'],
                     horizontal=True,key='min_research_v301_section',label_visibility='collapsed')
    if section=='Tổng quan':
        m=meta or {}
        with st.container(border=True):
            c=st.columns(4)
            for col,k in zip(c,('Vốn hóa','P/E','P/B','ROE')):
                col.metric(k, R.clean(m.get(k)) or '—')
            st.caption(valuation_note or 'Metadata tham chiếu; ngày định giá có thể khác phiên giá.')
        a,b=st.columns(2,gap='medium')
        with a:
            with st.container(border=True):
                st.markdown('**Doanh nghiệp và vị thế**')
                st.write(p['name'])
                st.caption(f'Nhóm nghiên cứu: {label}')
                evidence(load_evidence(code)['profile'],'Chưa có hồ sơ mô hình kinh doanh/cơ cấu doanh thu đã duyệt nguồn.')
        with b:
            with st.container(border=True):
                st.markdown('**Kết quả kinh doanh · tóm tắt**')
                blocks=R.financial_blocks(code)
                if blocks:
                    # Do not combine unlike source periods or silently select individual metrics across blocks.
                    block=blocks[0]
                    metrics(dict(list(block['values'].items())[:4]),2)
                    source_line(block)
                    st.caption('Xem đầy đủ từng nguồn ở Kết quả kinh doanh.')
                else: st.info('Chưa có chỉ tiêu tài chính trong kho cho mã này.')
    elif section=='Kết quả kinh doanh':
        blocks=R.financial_blocks(code)
        if not blocks: st.info('Chưa có dữ liệu tài chính định lượng.')
        for block in blocks:
            with st.container(border=True):
                st.markdown('**Chỉ tiêu tài chính theo nguồn**')
                metrics(block['values'],3); source_line(block)
        q=R.quarterly_growth(code)
        with st.container(border=True):
            st.markdown('**Tăng trưởng LNST công ty mẹ theo quý (YoY, %)**')
            if q:
                import pandas as pd
                d=pd.DataFrame(q).rename(columns={'period':'Quý','growth':'YoY (%)'})
                st.bar_chart(d,x='Quý',y='YoY (%)',height=235)
                st.dataframe(d,hide_index=True,use_container_width=True)
                st.caption('Nguồn: lnst_quy.csv · số % so cùng kỳ, không phải lợi nhuận tuyệt đối; ô thiếu không nội suy.')
            else: st.caption('Chưa có chuỗi tăng trưởng quý của mã này.')
        from stock_workspace_v302 import render_quarterly
        render_quarterly(code)
    elif section=='Luận điểm & rủi ro':
        notes=load_evidence(code)
        from research_ui_v30552 import render as render_compact
        try:
            render_compact(code,groups,notes)
        except (OSError,ValueError,TypeError,KeyError) as exc:
            # Preserve the previous rendering path if an optional data file is malformed.
            st.caption('Chưa đọc được giao diện tổng hợp: '+type(exc).__name__)
            from research_intelligence_v3052 import render_sector
            from research_context_v30551 import render_context
            render_context(code,notes,groups)
            st.caption(render_sector(code,groups,notes,R.drivers(code,groups)))
    elif section=='Định giá':
        if meta:
            st.caption(valuation_note or 'Metadata tham chiếu')
            cols=st.columns(4)
            for c,k in zip(cols,('P/E','P/B','ROE','Vốn hóa')):
                c.metric(k,R.clean(meta.get(k)) or '—')
        from research_broker_v305 import render_targets
        targets=load_evidence(code)['targets']
        render_targets(targets,eod_price_vnd,eod_date)
        st.caption("Nguồn bổ sung AlphaStock: dữ liệu ứng viên cần đối chiếu báo cáo gốc trước khi đưa vào định giá. Không tự nhập giá mục tiêu chưa duyệt.")
        st.link_button("Tra cứu báo cáo tại AlphaStock", "https://ai.alphastock.vn/tong-hop-bao-cao-phan-tich")
        st.link_button("Kiểm tra kho báo cáo và dashboard (GitHub Actions)", "https://github.com/yunaduong2022-prog/tram-tin-hieu-ck/actions")
        from research_intelligence_v3052 import target_history
        history=target_history(targets)
        with st.expander('Lịch sử thay đổi giá mục tiêu CTCK (đã duyệt)'):
            if history: st.dataframe(history,hide_index=True,use_container_width=True)
            else: st.caption('Chưa có báo cáo đã duyệt nguồn.')
            st.caption('Chỉ thay đổi giữa các mức mục tiêu gốc cùng CTCK; chưa điều chỉnh sự kiện doanh nghiệp. Không có báo cáo trước thì không tính thay đổi.')
        with st.container(border=True):
            st.markdown('**Lịch sử định giá trong kho**')
            hist=R.history(code)
            if hist:
                import pandas as pd
                d=pd.DataFrame(hist).set_index('date')
                from stock_workspace_v302 import meaningful_history
                for k in ('P/E','P/B'):
                    if meaningful_history(hist,k):
                        st.line_chart(d[[k]],height=180)
                    else:
                        st.caption(k+' · chưa đủ điểm biến động độc lập để vẽ biểu đồ hữu ích.')
                st.dataframe(d.reset_index(),hide_index=True,use_container_width=True)
                st.caption(f'fundamentals_history.csv · {len(hist)} ngày chụp; không gọi đây là lịch sử 3 năm nếu kho chưa đủ.')
            else: st.caption('Chưa có lịch sử định giá.')
    elif section=='So sánh ngành':
        label,stamp,ps=R.peers(code,groups)
        st.markdown('**'+label+'**')
        if len(ps)>1:
            st.dataframe(ps,hide_index=True,use_container_width=True)
            st.caption('Nguồn: fundamentals_history.csv · cùng ngày chụp '+stamp+' · rổ tham khảo, chưa đảm bảo tương đồng mọi mô hình kinh doanh.')
        else: st.info('Chưa có nhóm doanh nghiệp đối chiếu phù hợp cùng ngày chụp. Không tự ghép các mô hình khác nhau.')
    else:
        st.markdown('**Sự kiện và chất xúc tác**')
        evidence(load_evidence(code)['catalysts'],'Chưa có sự kiện riêng đã duyệt nguồn.')
        notes=load_evidence(code)
        from research_publish_v3055 import render_center
        render_center(code,notes)
        st.markdown('**Danh mục tài liệu đã duyệt · truy xuất nguồn từng ý**')
        for key,label in [('thesis','Luận điểm'),('risks','Rủi ro'),('targets','Định giá'),('profile','Hồ sơ')]:
            if notes[key]:
                with st.expander(label):
                    for x in notes[key]:
                        st.text(x.get('text') or f"{x['broker']} · {x['target_vnd']:,.0f} đ")
                        st.caption(x['source']+' · '+x['date'])
                        st.markdown('[Xem tài liệu gốc]('+x['url']+')')
        from research_sector_v3051 import sector_facts
        _,facts=sector_facts(code,groups)
        if facts:
            with st.expander('Nguồn số liệu chuyên ngành'):
                for x in facts: st.caption(x['title']+' · '+x['period']+' · '+x['source'])
        st.markdown('**Phạm vi dữ liệu**')
        st.caption('Danh mục: company_directory.csv; FA: bctc.csv và các bảng FA chuyên ngành; lịch sử định giá: fundamentals_history.csv; tăng trưởng LNST: lnst_quy.csv; nội dung nguồn đã duyệt: data/stock_research/<MÃ>.json.')
        st.caption('Các module giá, TA, FA, RS, dòng tiền và backtest hiện hữu vẫn ở nhóm Kỹ thuật và Dòng tiền. Không thu thập API trực tiếp khi mở trang.')
    st.caption('Nội dung phục vụ nghiên cứu, không phải khuyến nghị đầu tư.')
