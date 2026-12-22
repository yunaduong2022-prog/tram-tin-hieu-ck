"""Research workspace under existing stock chart; Streamlit native theme widgets."""
from __future__ import annotations
from datetime import date
import streamlit as st
import research_data_v301 as R


def fmt(v):
    return '—' if v is None else f'{v:,.2f}'.rstrip('0').rstrip('.').translate(str.maketrans(',.','.,'))


def source_line(block):
    st.caption(f"Dữ liệu tài chính MIN Chứng Khoán · Kỳ: {block['period'] or 'chưa xác định'} · Cập nhật/công bố: {block['updated'] or 'chưa có'}")
    if block['source']: st.caption('Nguồn: '+block['source'])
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
        # Recovery details remain in the internal data center.
        return notes
    except (OSError,ValueError,TypeError) as exc:
        st.warning('Chưa thể đọc dữ liệu phân tích của doanh nghiệp.')
        return {k:[] for k in ('profile','thesis','risks','catalysts','targets')}


def render(code, groups, meta=None, eod_price_vnd=None, eod_date=None, *, section=None, valuation_note=None):
    """Only active section reads its data. No OHLCV, no writes, no calls to vendor."""
    code=R.symbol(code)
    st.markdown('### Phân tích doanh nghiệp')

    p=R.profile(code)
    label,_=R.peer_group(code,groups)
    st.markdown(f'**{code} · {p["name"]}**')
    st.caption(' · '.join(x for x in (('Cao su & Bất động sản KCN' if code=='GVR' else label.replace(' (rổ ngành tham khảo)','')),p['exchange']) if x))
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
            st.caption(valuation_note or 'Dữ liệu định giá tham chiếu; ngày định giá có thể khác phiên giá.')
        a,b=st.columns(2,gap='medium')
        with a:
            with st.container(border=True):
                st.markdown('**Doanh nghiệp và vị thế**')
                st.write(p['name'])
                st.caption(f'Nhóm nghiên cứu: {label}')
                evidence(load_evidence(code)['profile'],'Chưa có thông tin mô hình kinh doanh phù hợp.')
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
                st.caption('Nguồn: Dữ liệu tài chính MIN Chứng Khoán · % so với cùng kỳ, không phải lợi nhuận tuyệt đối.')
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
            st.warning('Chưa thể hiển thị đầy đủ phân tích. Vui lòng thử lại.')
            # Never fall back to a view exposing pending or internal notes.
    elif section=='Định giá':
        if meta:
            st.caption(valuation_note or 'Dữ liệu định giá tham chiếu')
            cols=st.columns(4)
            for c,k in zip(cols,('P/E','P/B','ROE','Vốn hóa')):
                c.metric(k,R.clean(meta.get(k)) or '—')
        from research_broker_v305 import render_targets
        targets=load_evidence(code)['targets']
        render_targets(targets,eod_price_vnd,eod_date)
        st.link_button("Tra cứu báo cáo tại AlphaStock", "https://ai.alphastock.vn/tong-hop-bao-cao-phan-tich")
        from research_intelligence_v3052 import target_history
        history=target_history(targets)
        with st.expander('Lịch sử thay đổi giá mục tiêu CTCK'):
            if history: st.dataframe(history,hide_index=True,use_container_width=True)
            else: st.caption('Chưa có báo cáo phù hợp.')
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
                st.caption(f'Dữ liệu tài chính MIN Chứng Khoán · {len(hist)} mốc dữ liệu.')
            else: st.caption('Chưa có lịch sử định giá.')
    elif section=='So sánh ngành':
        label,stamp,ps=R.peers(code,groups)
        st.markdown('**'+label+'**')
        if len(ps)>1:
            st.dataframe(ps,hide_index=True,use_container_width=True)
            st.caption('Nguồn: Dữ liệu tài chính MIN Chứng Khoán · cùng ngày '+stamp+' · rổ tham khảo, chưa đảm bảo tương đồng mọi mô hình kinh doanh.')
        else: st.info('Chưa có nhóm doanh nghiệp đối chiếu phù hợp cùng ngày chụp. Không tự ghép các mô hình khác nhau.')
    else:
        st.markdown('**Sự kiện và chất xúc tác**')
        evidence(load_evidence(code)['catalysts'],'Chưa có thông tin sự kiện phù hợp.')
        notes=load_evidence(code)
        from client_presentation_v30553 import admin_panel
        admin_panel(st,code,notes,groups,R.ROOT)
        st.markdown('**Tài liệu tham khảo**')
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
    st.caption('Nội dung phục vụ nghiên cứu, không phải khuyến nghị đầu tư.')
