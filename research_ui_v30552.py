"""Compact evidence-based research view. No publishing, network, or changes to scoring."""
from datetime import date
from pathlib import Path
import html,re,math
from urllib.parse import quote
import research_data_v301 as R
import research_context_v30551 as C
import research_intelligence_v3052 as I
import research_sector_v3051 as S

# Company-specific lenses are monitoring topics, never claims of results.
LENSES={
 'GVR':('Cao su · đền bù đất · chuyển đổi đất KCN','Giá bán, sản lượng cao su, thu nhập đền bù, pháp lý và tiến độ cho thuê KCN.'),
 'VRE':('BĐS cho thuê bán lẻ','Tỷ lệ lấp đầy, giá thuê, NOI, diện tích thương mại, dòng tiền.'),
 'FPT':('Công nghệ · dịch vụ CNTT','Hợp đồng ký mới, thị trường nước ngoài, AI, biên lợi nhuận.'),
 'HPG':('Thép · sản xuất tích hợp','Giá thép, công suất, nguyên liệu, Dung Quất 2.'),
 'GMD':('Cảng biển · logistics','Công suất cảng, sản lượng container, giá dịch vụ.'),
}
for codes,lens in [(('VHM','NLG','KDH'),('BĐS nhà ở','Presales, người mua trả tiền trước, tồn kho và pháp lý dự án.')),(('MBB','ACB','VCB'),('Ngân hàng','NIM, CASA, tín dụng, nợ xấu và bao phủ nợ xấu.')),(('SSI','HCM','VCI'),('Chứng khoán','Dư nợ margin, thị phần, tự doanh và thanh khoản.')),(('DCM','DPM'),('Phân bón','Giá phân bón, giá khí đầu vào, sản lượng và biên lợi nhuận.'))]:
    for code in codes:LENSES[code]=lens

def lens(code,group):return LENSES.get(code,(group,S.TOPICS.get(group,'Cơ cấu kinh doanh, tăng trưởng, dòng tiền, đòn bẩy và định giá.')))

def fmt(v):
    try:
        v=float(v)
        if not math.isfinite(v):return '—'
    except (ValueError,TypeError):return '—'
    return f'{v:,.2f}'.rstrip('0').rstrip('.').translate(str.maketrans(',.','.,'))

def esc(s):return html.escape(str(s),quote=True)
def md(s):return I.emphasize(str(s))
def url(u):return esc(quote(R.source_url(u),safe=':/?&=%#@+;,~!$\'()*-._'))

def context_topic(code,item):
    text=item['text']; typ=item['type']
    if typ=='forecast':return 'Triển vọng lợi nhuận'
    if code=='GVR':
        if typ=='risk' and re.search('KCN|pháp lý|bàn giao',text,re.I):return 'Tiến độ và pháp lý KCN'
        if 'đền bù' in text.casefold() and not re.search('lợi nhuận.*tăng',text,re.I):return 'Thu nhập đền bù đất'
    return I.topic(text)

def build(code,groups,notes,root=R.ROOT,asof=None):
    """Keep source statuses separate. Context is not added to approved notes."""
    code=R.symbol(code);asof=asof or C.today()
    group,sections,sector=I.make_sections(code,groups,notes,root,asof)
    public=C.public_context(code,root,asof)
    for x in public:
        side='risks' if x['type']=='risk' else 'thesis'
        topic=context_topic(code,x)
        sections[side].setdefault(topic,[]).append(dict(text=x['text'],kind='public_'+x['type'],date=x['date'],source=x['source'],url=x['url']))
        # Explicit forecast downside is also relevant to the risk column, without changing its status.
        if x['type']=='forecast':
            match=re.search(r'(năm 20\d{2} giảm [^.;]+)',x['text'],re.I)
            if match:sections['risks'].setdefault('Triển vọng và độ bền lợi nhuận',[]).append(dict(text=match[1][0].upper()+match[1][1:]+'.',kind='public_forecast',date=x['date'],source=x['source'],url=x['url']))
    blocks=C.facts(code,root,asof)
    growth=next((b for b in blocks if b['label']=='Tăng trưởng LNST công ty mẹ YoY (%)'),None)
    valuation=next((b for b in blocks if b['label']=='Chỉ số tài chính/định giá tham chiếu'),None)
    # Quarter growth is supporting factual context, not a positive rating; retain negative quarters.
    if growth:
        item=dict(text='Tăng trưởng LNST công ty mẹ YoY: '+ ' · '.join(k+': '+fmt(v)+'%' for k,v in growth['values'].items()),kind='FA',date=growth['period'],source=growth['source'])
        t=next((k for k in sections['thesis'] if 'Kết quả kinh doanh' in k),None)
        if t:sections['thesis'][t].append(item)
        else:sections['watch'].setdefault('Kết quả kinh doanh theo quý',[]).append(item)
    # Other financial blocks remain available, without assigning neutral ratios a positive/negative sign.
    for b in blocks:
        if b is growth or b is valuation:continue
        sections['watch'].setdefault('FA theo nguồn',[]).append(dict(text=' · '.join(k+': '+fmt(v) for k,v in b['values'].items())+'. '+b['caution'],kind='FA',date=b['period'],source=b['source']))
    return dict(code=code,group=group,lens=lens(code,group),sections=sections,public=public,sector=sector,growth=growth,valuation=valuation,legacy=C.legacy_note(code,root),pending=C.reports(code,root,asof),drivers=R.drivers(code,groups,root))

def forecast_rows(items):
    """Only recognize explicit same-value multi-year forecasts; do not infer units or values otherwise."""
    out=[]
    for x in items:
        if x.get('type')!='forecast':continue
        t=x['text']
        m=re.search(r'(?:khoảng\s+)?([\d.]+)\s+tỷ đồng\s+cho từng năm\s+(20\d{2})\s+và\s+(20\d{2})',t,re.I)
        if not m:continue
        v=int(m[1].replace('.','')); y,z=int(m[2]),int(m[3])
        if z!=y+1 or v<=0:continue
        vals=[(y,v,'Dự phóng'),(z,v,'Dự phóng')]
        decline=re.search(r';\s*năm\s+(20\d{2})\s+giảm\s+(\d+(?:,\d+)?)%',t[m.end():],re.I)
        if decline and int(decline[1])==z+1:
            pct=float(decline[2].replace(',','.'))
            if 0<pct<100:vals.append((z+1,round(v*(1-pct/100),2),'Tính từ % giảm dự phóng'))
        out.append(dict(source=x['source'],date=x['date'],url=x['url'],label='LNST công ty mẹ' if 'cổ đông công ty mẹ' in t else 'Chỉ tiêu theo báo cáo',values=vals))
    return out

def sources(model,notes):
    # Consolidate identical URLs while retaining all publication dates and source links.
    links={}
    for r in [x for side in ('thesis','risks','catalysts') for x in notes.get(side,[])]+model['public']:
        u=R.source_url(r.get('url'))
        if u:links.setdefault(u,set()).add(str(r.get('source','')).split(' · ')[0]+' '+str(r.get('date','')))
    return [(u,' / '.join(sorted(names))) for u,names in links.items()]

LABEL={'FA':'Số liệu FA','report':'Đã duyệt','public_reported':'Số liệu theo nguồn · chưa duyệt hồ sơ','public_forecast':'Dự phóng CTCK · chưa duyệt hồ sơ','public_risk':'Rủi ro theo nguồn · chưa duyệt hồ sơ'}

def render(code,groups,notes,root=R.ROOT):
    import streamlit as st
    m=build(code,groups,notes,root);sec=m['sections']; name,topics=m['lens']
    st.caption('Trọng tâm: '+name+' · Phân biệt nội dung đã duyệt, thông tin công khai và FA.')
    v=m['valuation']
    if v:
        keys=[k for k in ('P/E','P/B','ROE (%)','Điểm FA') if k in v['values']]
        if keys:
            for col,k in zip(st.columns(len(keys)),keys):
                with col:
                    st.caption(k);st.markdown('**'+fmt(v['values'][k])+('x' if k in ('P/E','P/B') else '%' if k=='ROE (%)' else '')+'**')
            st.caption('FA tham chiếu · '+v['period'])
    def display(side):
        for i,(topic,items) in enumerate(sec[side].items(),1):
            st.markdown(f'**{i:02d} · '+md(topic)+'**')
            for item in items:
                st.markdown(md(item['text']))
                st.caption(LABEL.get(item['kind'],item['kind'])+' · '+item['date'])
        if not sec[side]:st.caption('Chưa có nội dung riêng đủ bằng chứng trong kho.')
    for col,side,title in zip(st.columns(2),('thesis','risks'),('🟢 Luận điểm & động lực tăng trưởng','🔴 Rủi ro cần theo dõi')):
        with col:
            with st.container(border=True):
                st.markdown('**'+title+'**');display(side)
    growth=m['growth']; forecasts=forecast_rows(m['public'])
    if growth or forecasts:
        with st.container(border=True):
            if growth:
                st.markdown('**Tăng trưởng LNST công ty mẹ · YoY (%)**')
                # Plotly keeps chronological order and signs; native theme applied by Streamlit.
                import plotly.graph_objects as go
                pairs=list(growth['values'].items())
                fig=go.Figure(go.Bar(x=[k for k,_ in pairs],y=[v for _,v in pairs],marker_color=['#299e85' if v>=0 else '#c36c70' for _,v in pairs],text=[fmt(v)+'%' for _,v in pairs],textposition='auto'))
                fig.update_layout(height=190,margin=dict(l=5,r=5,t=8,b=5),showlegend=False,yaxis=dict(zeroline=True,ticksuffix='%'),xaxis=dict(categoryorder='array',categoryarray=[k for k,_ in pairs]))
                st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False})
                st.caption('Nguồn lnst_quy.csv · tăng trưởng cùng kỳ, không phải LNST tuyệt đối.')
            for f in forecasts:
                st.markdown('**Dự phóng '+f['label']+' · '+md(f['source'])+'**')
                for col,(year,val,status) in zip(st.columns(len(f['values'])),f['values']):
                    with col:st.caption(str(year)+'F');st.markdown('**'+fmt(val)+' tỷ**');st.caption(status)
                st.caption(f['date']+' · Dự phóng, không phải kết quả thực tế. Giá trị tính từ % giảm là xấp xỉ.')
    if sec['watch']:
        with st.expander('Chỉ tiêu FA & yếu tố cần đối chiếu'):
            display('watch')
    if m['legacy']:
        with st.expander('Nhận định đầu tư riêng trước đây · lưu trữ'):
            # Keep compatibility with earlier UI regression and preserve original text verbatim.
            st.markdown('**Nhận định đầu tư riêng trước đây**');st.caption('Ghi chú nội bộ chưa xác minh lại; không phải nhận định hiện tại.');st.text(m['legacy'])
    if m['pending']:
        with st.expander(f'Báo cáo CTCK chờ kiểm chứng · {len(m["pending"])}'):
            for r in m['pending'][:12]:
                st.markdown(md(r['broker']+' · '+(r.get('date') or 'Ngày chưa xác nhận')+' · '+r['title'])+' · [Nguồn]('+quote(r['url'],safe=':/?&=%#@+-._')+')')
            st.caption('Tiêu đề ứng viên, chưa duyệt nội dung hoặc giá mục tiêu.')
            if len(m['pending'])>12:st.caption(f'Còn {len(m["pending"])-12} báo cáo trong kho.')
    with st.expander('Yếu tố theo dõi & ghi chú ngành (tham khảo)'):
        st.text(topics)
        for r in m['drivers']:st.text(r['Nội dung'])
        for r in notes.get('catalysts',[]):st.text(r['text'])
        st.caption('Không mặc định doanh nghiệp có các rủi ro hay động lực này nếu chưa có bằng chứng riêng.')
    with st.expander('Research Data Center · trạng thái hồ sơ'):
        st.caption(' · '.join(f'{label}: {len(notes.get(k,[]))}' for k,label in [('thesis','Luận điểm đã duyệt'),('risks','Rủi ro đã duyệt'),('targets','Giá mục tiêu đã duyệt')]))
        st.markdown('[Kho báo cáo và kiểm chứng](https://github.com/yunaduong2022-prog/tram-tin-hieu-ck/actions/workflows/min_research_collect_v3051.yml)')
    links=sources(m,notes)
    parts=[f'[{md(label)}]({quote(u,safe=":/?&=%#@+-._")})' for u,label in links]
    if growth or v or m['sector'] or sec['watch']:parts.append('Kho FA MIN Trading')
    if m['legacy'] or m['drivers']:parts.append('Ghi chú nội bộ (tham khảo)')
    st.caption('Nguồn tổng hợp: '+(' · '.join(parts) if parts else 'chưa có nguồn phù hợp')+'.')
