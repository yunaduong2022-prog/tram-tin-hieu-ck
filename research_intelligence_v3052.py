"""Read-only, evidence-linked research synthesis; no network, no TA/FA scoring changes."""
from datetime import date
import re
import research_sector_v3051 as S
import research_data_v301 as R

RETAIL_LEASE='BĐS cho thuê bán lẻ'

def group_for(code,groups):
    g=S.group_for(code,groups)
    return RETAIL_LEASE if g=='Thương mại – bán lẻ' else g

RULES=(('Người mua trả tiền trước và doanh số bán',r'người mua trả tiền trước|presales|doanh số bán|ứng trước'),('Hàng tồn kho và vốn đầu tư',r'tồn kho'),('Tiến độ và pháp lý dự án',r'pháp lý|tiến độ|shophouse|mở bán|bàn giao|khởi công|quỹ đất'),('Chất lượng dòng tiền',r'dòng tiền|\bCFO\b'),('Chất lượng lợi nhuận',r'thanh lý|thoái vốn|thu nhập tài chính|bất thường'),('Chi phí và hiệu quả vận hành',r'biên NOI|chi phí vận hành|biên lợi nhuận'),('Hoạt động cho thuê',r'cho thuê|lấp đầy|lưu lượng khách|giá thuê'),('Đòn bẩy và nghĩa vụ nợ',r'nợ vay|nợ ròng|đòn bẩy|trái phiếu|đáo hạn'),('Chất lượng tài sản ngân hàng',r'nợ xấu|nợ nhóm 2|bao phủ|chi phí tín dụng'),('Tín dụng và nguồn vốn',r'\bNIM\b|\bCASA\b|tín dụng'),('Hoạt động chứng khoán',r'margin|tự doanh|thị phần'),('Đơn hàng và triển vọng',r'backlog|hợp đồng|đơn hàng'),('Sản lượng và chi phí đầu vào',r'sản lượng|công suất|nguyên liệu'),('Kết quả kinh doanh và triển vọng',r'doanh thu|lợi nhuận|\bLNST\b|\bLNTT\b|\bROE\b'))

def topic(text):
    return next((t for t,rx in RULES if re.search(rx,text,re.I)),'Thông tin doanh nghiệp')

def make_sections(code,groups,notes,root=R.ROOT,asof=None):
    group=group_for(code,groups);_,facts=S.sector_facts(code,groups,root,asof)
    sections={k:{} for k in ('thesis','risks','watch')};used=set()
    def add(side,t,item):
        # Exact duplicates only; do not silently remove distinct opinions or periods.
        key=(side,' '.join(item['text'].casefold().split()))
        if key in used:return
        used.add(key);sections[side].setdefault(t,[]).append(item)
    for side in ('thesis','risks'):
        for r in sorted(notes.get(side,[]),key=lambda x:x['date'],reverse=True):
            add(side,topic(r['text']),dict(text=r['text'],kind='report',date=r['date'],source=r['source']))
    for f in facts:
        title=f['title'];t=topic(title);side='watch';text=f['text']
        # Signed CFO is a warning or supportive data, not an automatic investment conclusion.
        if title=='Dòng tiền hoạt động kinh doanh':side='risks' if 'Dòng tiền âm' in text else 'watch'
        elif title=='Đòn bẩy tài chính':
            # Put facts with existing debt topic, never assign a favorable label from ratio alone.
            t='Đòn bẩy và nghĩa vụ nợ'
        elif title=='Chỉ tiêu tài chính theo ngành':t=title
        if side=='watch':
            if t in sections['risks'] and t not in sections['thesis']:side='risks'
            elif t in sections['thesis'] and t not in sections['risks']:side='thesis'
            elif group==RETAIL_LEASE and title=='Đòn bẩy tài chính' and 'Hoạt động cho thuê' in sections['thesis']:
                # VRE existing occupancy note contains net debt; keep gross debt explicitly separate in same evidence group.
                side='thesis';t='Hoạt động cho thuê'
        if group==RETAIL_LEASE and title in ('Người mua trả tiền trước ngắn hạn','Hàng tồn kho ròng'):side='watch'
        add(side,t,dict(text=text,kind='FA',date=f['period'],source=f['source']))
    return group,sections,facts

# Render untrusted report text as literal HTML-escaped Markdown with numeric emphasis only.
def emphasize(s):
    import html
    s=html.escape(s,quote=False)
    s=re.sub(r'([\\`*_{}\[\]#!|])',r'\\\1',s)
    return re.sub(r'(?<!\w)([+−-]?\d[\d.,]*(?:\s*(?:%|tỷ đồng|tỷ|lần|bps)))(?!\w)',r'**\1**',s)

def render_sector(code,groups,notes,drivers=()):
    import streamlit as st
    group,sections,facts=make_sections(code,groups,notes)
    st.caption('Nhóm phân tích: '+group+' · Nhận định nguồn và số liệu FA phân biệt theo kỳ; không tự suy ra nguyên nhân hoặc tín hiệu mua/bán.')
    def display(side):
        for i,(t,items) in enumerate(sections[side].items(),1):
            st.markdown(f'**{i:02d} · {t}**')
            for item in items:
                prefix=('Số liệu FA · ' if item['kind']=='FA' else 'Báo cáo · ')+item['date']+': '
                st.markdown(emphasize(prefix+item['text']))
        if not sections[side]:st.caption('Chưa có luận điểm/rủi ro riêng đủ bằng chứng đã duyệt.')
    for col,side,label in zip(st.columns(2),('thesis','risks'),('🟢 Luận điểm từ nguồn đã duyệt','🔴 Rủi ro cần theo dõi')):
        with col:
            with st.container(border=True):st.markdown('**'+label+'**');display(side)
    if sections['watch']:
        with st.container(border=True):
            st.markdown('**Các chỉ tiêu và yếu tố cần đối chiếu**');display('watch')
    with st.expander('Các yếu tố cần bổ sung hoặc xác minh'):
        st.text(S.TOPICS.get('Thương mại – bán lẻ' if group==RETAIL_LEASE else group,'Cơ cấu kinh doanh, tăng trưởng, dòng tiền, đòn bẩy và định giá.'))
        st.caption('Chưa có tài liệu theo dự án thì không kết luận pháp lý, tiến độ hoặc nguyên nhân biến động. Dự phóng không phải kết quả đã ghi nhận.')
    if notes.get('catalysts'):
        with st.expander('Sự kiện và chất xúc tác đã ghi nhận'):
            for x in notes['catalysts']:st.markdown(emphasize(x['text']))
    if drivers:
        with st.expander('Ghi chú ngành nội bộ (tham khảo)'):
            for x in drivers:st.text(x.get('Nội dung',''))
    return S.source_summary(notes,facts,tuple(x.get('Nguồn') or 'Ghi chú nội bộ chưa xác minh' for x in drivers))

def target_history(targets,asof=None):
    asof=asof or date.today(); by={}
    for x in targets:
        try:d=date.fromisoformat(x['date']);v=R.number(x['target_vnd']);b=x['broker'].strip()
        except (KeyError,TypeError,ValueError):continue
        if d>asof or not b or v is None or v<=0:continue
        by.setdefault(b.casefold(),{}).setdefault(d,[]).append(x)
    rows=[]
    for dates in by.values():
        prev=None
        for d,xs in sorted(dates.items()):
            vals={R.number(x['target_vnd']) for x in xs}
            if len(vals)!=1:prev=None;continue
            x=xs[0];v=next(iter(vals));rows.append({'CTCK':x['broker'],'Ngày':d.isoformat(),'Mục tiêu (đ)':v,'Thay đổi (%)':None if prev is None else round((v/prev-1)*100,2),'Nguồn':x.get('url','')});prev=v
    return rows
