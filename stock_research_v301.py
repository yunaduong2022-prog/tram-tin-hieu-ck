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
    try: return R.research_notes(code)
    except (OSError,ValueError,TypeError) as exc:
        st.warning('Hồ sơ có lỗi định dạng hoặc chưa hợp lệ: '+type(exc).__name__)
        return {k:[] for k in ('profile','thesis','risks','catalysts','targets')}


def render(code, groups, meta=None, eod_price_vnd=None, eod_date=None, *, section=None, valuation_note=None):
    """Only active section reads its data. No OHLCV, no writes, no calls to vendor."""
    code=R.symbol(code)
    st.markdown('### Hồ sơ nghiên cứu doanh nghiệp')
    st.caption('Stock Research Intelligence · V3.0.2.1 · dữ liệu lưu sẵn, chỉ đọc mã đang xem')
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
        a,b=st.columns(2)
        with a:
            st.markdown('**Luận điểm đầu tư đã duyệt nguồn**')
            evidence(notes['thesis'],'Chưa có luận điểm riêng đã duyệt nguồn.')
        with b:
            st.markdown('**Rủi ro doanh nghiệp đã duyệt nguồn**')
            evidence(notes['risks'],'Chưa có đánh giá rủi ro riêng đã duyệt nguồn.')
        st.markdown('**Động lực và yếu tố theo dõi có sẵn trong kho**')
        d=R.drivers(code,groups)
        if not d: st.caption('Chưa có nội dung phù hợp với nhóm nghiên cứu này.')
        for r in d:
            st.text(f"{r.get('Phạm vi','')} · {r.get('Loại','')}: {r.get('Nội dung','')}")
            st.caption(' · '.join(x for x in (r.get('Giá trị'),r.get('Đơn vị'),r.get('Cập nhật'),r.get('Nguồn') or 'Ghi chú nội bộ, chưa có nguồn xác minh') if x))
        note=R.archived_note(code)
        if note:
            with st.expander('Nhận định lưu trữ (không coi là nhận định hiện tại)'):
                st.warning('Tài liệu nội bộ cũ, có thể chứa giá hoặc khuyến nghị đã hết hiệu lực. Không dùng làm tín hiệu hiện tại.')
                st.text(note)
                st.caption(f'Nguồn: data/nhan_dinh_ma/{code}.md · ngày/nội dung chưa được xác minh lại.')
    elif section=='Định giá':
        if meta:
            st.caption(valuation_note or 'Metadata tham chiếu')
            cols=st.columns(4)
            for c,k in zip(cols,('P/E','P/B','ROE','Vốn hóa')):
                c.metric(k,R.clean(meta.get(k)) or '—')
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
        with st.container(border=True):
            st.markdown('**Giá mục tiêu các CTCK**')
            notes=load_evidence(code)
            c=R.consensus(notes['targets'],eod_price_vnd)
            if c['rows']:
                metrics({'Giá mục tiêu trung vị (đ)':c['median'],'Thấp nhất (đ)':c['min'],'Cao nhất (đ)':c['max'],'Số CTCK':len(c['rows'])})
                if c['upside'] is not None: st.caption(f"Chênh lệch với giá EOD {eod_date or 'chưa rõ ngày'} ({fmt(eod_price_vnd)} đ): {c['upside']:+.1f}%")
                for r in c['rows']:
                    st.text(f"{r['broker']} · {fmt(r['target_vnd'])} đ · {r['rating']} · {r['date']}")
                    st.link_button(r['source'],r['url'])
            else: st.info('Chưa có báo cáo giá mục tiêu đã duyệt nguồn trong 180 ngày gần nhất.')
            st.caption('Một báo cáo gần nhất/CTCK trong 180 ngày; không phải định giá nội bộ hay khuyến nghị của MIN Trading.')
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
        st.markdown('**Phạm vi dữ liệu**')
        st.caption('Danh mục: company_directory.csv; FA: bctc.csv và các bảng FA chuyên ngành; lịch sử định giá: fundamentals_history.csv; tăng trưởng LNST: lnst_quy.csv; nội dung nguồn đã duyệt: data/stock_research/<MÃ>.json.')
        st.caption('Các module giá, TA, FA, RS, dòng tiền và backtest hiện hữu vẫn ở nhóm Kỹ thuật và Dòng tiền. Không thu thập API trực tiếp khi mở trang.')
    st.caption('Nội dung phục vụ nghiên cứu, không phải khuyến nghị đầu tư.')
