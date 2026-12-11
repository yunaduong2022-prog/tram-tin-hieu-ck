"""Presentation-only reading layer. No signal, scoring or trade decisions."""
from stock_foundation_v310 import number,fmt_vn
from html import escape
VERSION='V3.1.3'

def neutral_conclusion(conc,frames):
    if conc is None:return None
    kind=conc.get('kind')
    label={'green':'TÍCH CỰC VỀ KỸ THUẬT','red':'THẬN TRỌNG','amber':'CHƯA ĐỒNG THUẬN'}.get(kind,'CHƯA XÁC ĐỊNH')
    parts=[]
    for k,name in [('D','Ngày'),('W','Tuần'),('M','Tháng')]:
        f=frames.get(k) or {};d=f.get('dir')
        parts.append(name+': '+({1:'nghiêng tăng',0:'đi ngang',-1:'nghiêng giảm'}.get(d,'chưa rõ') if f.get('enough') else 'thiếu dữ liệu'))
    return dict(conc,verdict=label,text=' · '.join(parts)+'. Thiên hướng chỉ báo, không phải tín hiệu vào lệnh.')

def model_html(html):
    # Only model-output labels in the separate research detail, never engine data.
    for a,b in [('Mục tiêu kịch bản 1','Mốc mô hình ATR 1'),('Mục tiêu kịch bản 2','Mốc mô hình ATR 2'),('Vùng vào dự kiến','Vùng mô hình tham chiếu'),('Vùng giá dự kiến','Vùng mô hình tham chiếu'),('Mức vô hiệu','Mốc mô hình mất hiệu lực'),('Cắt lỗ nếu sai','Mốc mô hình mất hiệu lực'),('Mục tiêu (kịch bản giảm)','Mốc mô hình giảm'),('Mục tiêu 1','Mốc mô hình 1'),('Mục tiêu 2','Mốc mô hình 2'),('R:R 1:2','2R giả định'),('R:R 1:3','3R giả định'),('giá có thể đi ngược dự báo nên luôn cần cắt lỗ.','không phải tín hiệu vào lệnh.'),('chưa có lợi thế rõ ràng, nên đứng ngoài và chờ.','chưa có thiên hướng rõ ràng.')]:
        html=html.replace(a,b)
    return html

def period_readout(periods,values):
    """Strictly adjacent visible periods; no comparison across a missing bar."""
    if len(periods)!=len(values) or len(values)<2:return ''
    a,b=map(number,values[-2:]);prev,cur=periods[-2:]
    if a is None or b is None:return ''
    direction='tăng' if b>a else 'giảm' if b<a else 'đi ngang'
    msg=f'{cur}: {direction} so với {prev}'
    if a>0:msg+=' ('+fmt_vn((b/a-1)*100,1,True)+'%)'
    elif a<=0:msg+=' (không tính % khi nền không dương)'
    return msg+'.'

def peer_readout(own,med):
    parts=[]
    for k,label in [('ROE (%)','ROE'),('Nợ vay/VCSH (lần)','Nợ vay/VCSH'),('Tăng trưởng LNST (%)','Tăng trưởng LNST')]:
        x,y=number(own.get(k)),number(med.get(k))
        if x is not None and y is not None:parts.append(label+(' cao hơn' if x>y else ' thấp hơn' if x<y else ' bằng')+' trung vị nhóm')
    return ' · '.join(parts)

def research_cards(st,facts,watch):
    # Separate sourced facts and monitoring items; do not turn them into approved opinions.
    st.markdown('**Dữ kiện & yếu tố cần theo dõi**')
    groups=[('Động lực / dữ kiện',facts),('Rủi ro & điều cần xác minh',watch)]
    active=[(label,rows) for label,rows in groups if rows]
    for col,(label,rows) in zip(st.columns(len(active)),active):
        with col:
            st.markdown('**'+label+'**')
            for title,text,source in rows:
                st.html('<div style="border:1px solid rgba(128,145,160,.22);border-radius:7px;padding:9px 11px;margin:3px 0;font-size:13px;line-height:1.45"><b>'+escape(str(title))+'</b><div>'+escape(str(text))+'</div><small style="opacity:.72">'+escape(str(source))+'</small></div>')
    st.caption('Tổng hợp tự động · chưa phải luận điểm đã duyệt; không dự báo lợi nhuận.')
