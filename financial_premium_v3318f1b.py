"""PHR financial presentation only. Uses the validated F1A extract unchanged."""
from decimal import Decimal as D
from html import escape
import financial_easy_read_v3318 as F

VERSION='V3318F1B'
STOCKS=frozenset(k for _,keys,_ in F.GROUPS[:2] for k in keys)
MODES=('Quý','Năm','TTM')
KPI=('revenue','parent_profit','gross_profit','assets','equity','cfo')
COLORS={True:dict(panel='#192330',card='#253243',line='#39495B',text='#F1F5F9',muted='#B4C2D2',accent='#65D9BB',blue='#89B0FF',green='#53D6AB',red='#FF8995',gold='#E9BE74',purple='#B7A0EE',gradient='linear-gradient(115deg,#20594B,#1B343B 45%,#192330)'),False:dict(panel='#FFFFFF',card='#F0F5F3',line='#DCE4E1',text='#101820',muted='#526475',accent='#00875A',blue='#2859AD',green='#00804B',red='#C32940',gold='#936600',purple='#7155A5',gradient='linear-gradient(115deg,#DCEFE5,#E5F2EB 60%,#F0F5F3)')}
COLOR_KEYS={'revenue':'blue','parent_profit':'green','gross_profit':'green','operating_profit':'blue','other_profit':'gold','pretax_profit':'purple','current_assets':'green','noncurrent_assets':'blue','assets':'blue','equity':'green','liabilities':'gold','borrowings':'red','cogs':'blue','selling':'green','admin':'gold','financial_expense':'purple','interest':'red','cfo':'green','cfi':'blue','cff':'gold'}

def shift(q,n):
    y,r=divmod(q[0]*4+q[1]-1+n,4);return y,r+1

def period_label(q,mode):
    if mode=='Năm':return str(q[0])
    return ('TTM ' if mode=='TTM' else '')+F.label(q)

def aggregate(data,mode):
    """Complete periods only; balance sheet uses closing point, never a sum."""
    if mode not in MODES:raise ValueError('Unknown period mode')
    allq=sorted(set().union(*(set(s) for s in data.values())))
    if not allq:return {k:{} for k in data},[]
    span=[shift(allq[0],i) for i in range((allq[-1][0]-allq[0][0])*4+allq[-1][1]-allq[0][1]+1)]
    if mode=='Quý':ends=span
    else:ends=[q for q in span[3:] if mode=='TTM' or q[1]==4]
    out={k:{} for k in data}
    for q in ends:
        window=[shift(q,i) for i in (-3,-2,-1,0)]
        for k,s in data.items():
            if mode=='Quý' or k in STOCKS:
                if q in s:out[k][q]=s[q]
            elif all(t in s for t in window):out[k][q]=sum(s[t] for t in window)
    return out,ends

def ratio(a,b):return a/b*100 if a is not None and b is not None and b>0 else None

def delta(s,q):
    a,b=s.get(q),s.get(shift(q,-4))
    return (a/b-1)*100 if a is not None and b is not None and b>0 else None

def fmt(v):return F.fmt(v)

def pct(v):return '—' if v is None else fmt(v)+'%'

def signed_pct(v):return '—' if v is None else ('+' if v>0 else '')+pct(v)

def head_html(num,title,dark,anchor=None,subtitle=''):
    p=COLORS[bool(dark)];aid=f' id="{escape(anchor)}"' if anchor else ''
    return (f'<div{aid} class="min-f1b-head" style="scroll-margin-top:110px;background:{p["gradient"]};border-left:3px solid {p["accent"]};border-radius:8px;padding:9px 12px;color:{p["text"]};display:flex;gap:8px;align-items:center;flex-wrap:wrap">'
            f'<b style="color:{p["accent"]}">{escape(num)}</b><b style="font-size:16px">{escape(title)}</b><span style="margin-left:auto;font-size:12px;color:{p["muted"]}">{escape(subtitle)}</span></div>')

def kpi_html(data,q,mode,dark):
    p=COLORS[bool(dark)];cards=[]
    for k in KPI:
        value=data[k].get(q);change=delta(data[k],q)
        color=p['muted'] if change is None or change==0 or k in STOCKS else p['green'] if change>0 else p['red']
        name=F.METRICS[k][0];period=F.label(q)+' · cuối kỳ' if k in STOCKS else period_label(q,mode)
        detail=signed_pct(change)+' YoY' if change is not None else 'Chưa đủ kỳ so sánh YoY'
        cards.append(f'<div class="min-f1b-kpi" style="background:linear-gradient(130deg,{p["card"]},{p["panel"]});border:1px solid {p["line"]};border-radius:9px;padding:10px;min-width:0"><div style="font-size:12px;color:{p["muted"]}">{escape(name)} · {escape(period)}</div><div style="font-size:22px;font-weight:750;color:{p["text"]};font-variant-numeric:tabular-nums">{fmt(value)}'+(' tỷ' if value is not None else '')+f'</div><div style="font-size:12px;color:{color}">{escape(detail)}</div></div>')
    return '<style>.min-f1b-kpis{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:8px}@media(max-width:1250px){.min-f1b-kpis{grid-template-columns:repeat(3,minmax(0,1fr))}}@media(max-width:580px){.min-f1b-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}}</style><div class="min-f1b-kpis">'+''.join(cards)+'</div>'

def figure(data,qs,mode,dark,kind):
    import plotly.graph_objects as go
    p=COLORS[bool(dark)];fig=go.Figure();x=[period_label(q,mode) for q in qs]
    groups={'earnings':('revenue','parent_profit'),'profit':('gross_profit','operating_profit','other_profit','pretax_profit'),'assets':('current_assets','noncurrent_assets'),'funding':('equity','liabilities'),'cost':('cogs','selling','admin','financial_expense'),'cash':('cfo','cfi','cff')}
    keys=groups[kind];stack=kind in ('assets','funding')
    for k in keys:
        vals=[data[k].get(q) for q in qs]
        if stack:
            # A partially observed or inconsistent stack must not masquerade as a total.
            vals=[v if valid_composition(data,q,keys,'assets') else None for q,v in zip(qs,vals)]
        # Expenses are signed source observations: reverse sign, not abs(), so reversals remain negative.
        ys=[float(-v if kind=='cost' else v) if v is not None else None for v in vals]
        c=p[COLOR_KEYS[k]]
        fig.add_bar(name=F.METRICS[k][0],x=x,y=ys,marker_color=c,customdata=[fmt(v) for v in vals],hovertemplate='%{x} · %{fullData.name}: %{customdata} tỷ (dấu nguồn)<extra></extra>')
        zeros=[i for i,v in enumerate(ys) if v==0]
        if zeros and not stack:
            fig.add_scatter(x=[x[i] for i in zeros],y=[0]*len(zeros),mode='markers',marker=dict(color=c,size=7,symbol='line-ew'),name=F.METRICS[k][0],showlegend=False,hovertemplate='%{x} · %{fullData.name}: 0 tỷ<extra></extra>')
    if kind in ('earnings','cost'):
        numerator='gross_profit' if kind=='earnings' else 'cogs'
        r=[ratio((-data[numerator][q] if kind=='cost' else data[numerator][q]) if q in data[numerator] else None,data['revenue'].get(q)) for q in qs]
        fig.add_scatter(x=x,y=[float(v) if v is not None else None for v in r],name='Biên gộp' if kind=='earnings' else 'Giá vốn / doanh thu',mode='lines+markers',yaxis='y2',line=dict(color=p['gold'],width=2),connectgaps=False,customdata=[pct(v) for v in r],hovertemplate='%{x} · %{fullData.name}: %{customdata}<extra></extra>')
        fig.update_layout(yaxis2=dict(title='%',overlaying='y',side='right',showgrid=False,zeroline=False,ticksuffix='%'))
    if kind=='funding':
        vals=[data['borrowings'].get(q) for q in qs]
        fig.add_scatter(x=x,y=[float(v) if v is not None else None for v in vals],name='Nợ vay (nằm trong nợ phải trả)',mode='lines+markers',line=dict(color=p['red'],width=2),connectgaps=False,customdata=[fmt(v) for v in vals],hovertemplate='%{x} · Nợ vay: %{customdata} tỷ<extra></extra>')
    fig.update_layout(height=275,barmode='stack' if stack else 'group',bargap=.23,margin=dict(l=54,r=54 if kind in ('earnings','cost') else 14,t=12,b=68),paper_bgcolor=p['panel'],plot_bgcolor=p['panel'],font=dict(color=p['text'],size=11),legend=dict(orientation='h',yanchor='top',y=-.18,x=0,font=dict(size=10)),xaxis=dict(type='category',categoryorder='array',categoryarray=x,tickangle=0),yaxis=dict(title='Tỷ đồng',gridcolor=p['line'],zeroline=True,zerolinecolor=p['muted'],rangemode='tozero'),hovermode='closest',separators=',.')
    return fig

def valid_composition(data,q,keys,total):
    vals=[data[k].get(q) for k in keys];t=data[total].get(q)
    return t is not None and t>0 and all(v is not None and v>=0 for v in vals) and abs(sum(vals)-t)<=D('.00001')

def donut(data,q,keys,total,dark):
    import plotly.graph_objects as go
    p=COLORS[bool(dark)];vals=[data[k].get(q) for k in keys];t=data[total].get(q)
    if not valid_composition(data,q,keys,total):return None
    fig=go.Figure(go.Pie(labels=[F.METRICS[k][0] for k in keys],values=[float(v) for v in vals],hole=.68,sort=False,direction='clockwise',marker=dict(colors=[p[COLOR_KEYS[k]] for k in keys]),textinfo='percent',textposition='inside',hovertemplate='%{label}: %{customdata} tỷ · %{percent}<extra></extra>',customdata=[fmt(v) for v in vals]))
    fig.update_layout(height=210,margin=dict(l=10,r=10,t=8,b=36),paper_bgcolor=p['panel'],font=dict(color=p['text'],size=11),legend=dict(orientation='h',x=.5,xanchor='center',y=-.06),annotations=[dict(text=fmt(t)+'<br><span style="font-size:10px">tỷ đồng</span>',x=.5,y=.5,showarrow=False,font=dict(size=16,color=p['text']))])
    return fig

def raw_rows(data,qs,mode,keys):
    return [{'Chỉ tiêu (tỷ đồng)':F.METRICS[k][0],**{period_label(q,mode):fmt(data[k].get(q)) for q in qs}} for k in keys]

def quality_note(data,q):
    g=delta(data['gross_profit'],q);p=delta(data['parent_profit'],q)
    op=delta(data['operating_profit'],q);other=data['other_profit'].get(q);pre=data['pretax_profit'].get(q)
    note=[]
    if p is not None and g is not None and p>0 and g<0:note.append('LNST cổ đông mẹ tăng cùng kỳ trong khi lợi nhuận gộp giảm.')
    if op is not None:note.append('LN thuần HĐKD '+signed_pct(op)+' YoY.')
    share=ratio(other,pre)
    if share is not None:note.append('Lợi nhuận khác / LNTT: '+pct(share)+'.')
    return ' '.join(note) or 'Đọc riêng lợi nhuận gộp, hoạt động kinh doanh và lợi nhuận khác; chưa đủ dữ liệu để nhận định cùng kỳ.'

def render(st,code,dark=True,interactive=True):
    if str(code).strip().upper()!='PHR':return False
    from financial_dashboard_r2_v3318f3d import load, source_caption
    try:data,meta=load(st)
    except (OSError,ValueError,TypeError,KeyError,AttributeError):return False
    return render_data(st,'PHR',data,meta,source_caption(meta),dark=dark,interactive=interactive)

def render_data(st,code,data,meta,caption,dark=True,interactive=True):
    if code not in ('PHR','IDC'):
        from financial_dashboard_hose_v3318f3e2b import scope
        if code not in scope() or meta.get('symbol')!=code:return False
    period_key='phr3171_fin_period' if code=='PHR' else 'idc_f3e1_fin_period' if code=='IDC' else 'hose_f3e2b_fin_period_'+code
    chart_key='phr_f1b_' if code=='PHR' else 'idc_f3e1_' if code=='IDC' else 'hose_f3e2b_'+code+'_'
    anchor_prefix='phr-snapshot-' if code=='PHR' else 'idc-f3e1-' if code=='IDC' else 'hose-f3e2b-'+code.lower()+'-'
    st.html(head_html('02','Bức tranh tài chính — '+code,dark,subtitle='Vietcap · '+str(meta['period_end'])))
    mode=st.radio('Kỳ biểu đồ tài chính',MODES,horizontal=True,key=period_key) if interactive else 'Quý'
    d,ends=aggregate(data,mode)
    st.caption(caption+' '+meta['period_start']+'–'+meta['period_end']+' · công bố gần nhất theo nguồn '+meta['latest_public_date']+' · tỷ đồng. Năm/TTM chỉ cộng đủ bốn quý; tài sản và nguồn vốn là số cuối kỳ.')
    if not ends:
        for num,title,aid in (('02a','Kết quả kinh doanh',anchor_prefix+'minkq'),('','Chất lượng tăng trưởng lợi nhuận',anchor_prefix+'minprofit'),('02d','Lưu chuyển tiền tệ',anchor_prefix+'mincash')):st.html(head_html(num,title,dark,aid))
        st.info('Chưa đủ dữ liệu cho kỳ đã chọn.');return True
    q=ends[-1];qs=ends[-8:];st.html(kpi_html(d,q,mode,dark))
    if code=='IDC' and mode=='Quý':
        previous=shift(q,-1)
        parts=[]
        for k in ('revenue','parent_profit','gross_profit'):
            a,b=d[k].get(q),d[k].get(previous)
            change=(a/b-1)*100 if a is not None and b is not None and b>0 else None
            parts.append(F.METRICS[k][0]+' '+signed_pct(change))
        st.caption('QoQ · '+' · '.join(parts))
    config={'displaylogo':False,'responsive':True}
    def plot(kind):st.plotly_chart(figure(d,qs,mode,dark,kind),use_container_width=True,theme=None,key=chart_key+kind,config=config)
    def table(keys):
        with st.expander('Xem số liệu '+mode.lower()+' · dấu gốc'):
            st.dataframe(raw_rows(d,qs,mode,keys),hide_index=True,use_container_width=True)
    st.html(head_html('02a','Kết quả kinh doanh & chất lượng lợi nhuận',dark,anchor_prefix+'minkq','LNST mẹ · '+mode))
    a,b=st.columns(2,gap='small')
    with a:
        with st.container(border=True):
            st.markdown('**Doanh thu, LNST mẹ & biên gộp**');plot('earnings');table(('revenue','parent_profit'))
    with b:
        with st.container(border=True):
            st.markdown('**Cơ cấu lợi nhuận**');plot('profit');table(F.GROUPS[3][1])
    st.html(head_html('','Chất lượng tăng trưởng lợi nhuận',dark,anchor_prefix+'minprofit',period_label(q,mode)))
    st.info(quality_note(d,q))
    st.caption('LN thuần HĐKD có thể bao gồm tài chính và liên kết; không đồng nghĩa với lợi nhuận cốt lõi. Không cộng chồng các chỉ tiêu lợi nhuận.')
    st.html(head_html('02b','Tài sản & nguồn vốn',dark,subtitle='Số cuối kỳ · '+F.label(q)))
    a,b=st.columns(2,gap='small')
    for col,kind,total,keys,rawkeys in ((a,'assets','assets',('current_assets','noncurrent_assets'),F.GROUPS[0][1]),(b,'funding','assets',('equity','liabilities'),F.GROUPS[1][1])):
        with col:
            with st.container(border=True):
                st.markdown('**Cơ cấu tài sản**' if kind=='assets' else '**Cơ cấu nguồn vốn**')
                fig=donut(d,q,keys,total,dark)
                if fig is not None:st.plotly_chart(fig,use_container_width=True,theme=None,key=chart_key+'donut_'+kind,config=config)
                else:st.info('Chưa đủ dữ liệu cơ cấu cân đối.')
                plot(kind);table(rawkeys)
    st.caption('Nợ vay là thành phần của nợ phải trả; đường nợ vay không cộng vào cột chồng. Tiền, tồn kho, phải thu và nợ ngắn/dài hạn có trong bảng chi tiết.')
    a,b=st.columns(2,gap='small')
    with a:
        with st.container(border=True):
            st.html(head_html('02c','Cơ cấu chi phí',dark));plot('cost');table(F.GROUPS[4][1]);st.caption('Đảo dấu nguồn để khoản chi thông thường hướng lên; hoàn nhập vẫn hướng xuống. Lãi vay nằm trong chi phí tài chính, chỉ xem riêng trong bảng.')
    with b:
        with st.container(border=True):
            st.html(head_html('02d','Lưu chuyển tiền tệ',dark,anchor_prefix+'mincash'));plot('cash');table(F.GROUPS[5][1]);st.caption('Dòng tiền giữ dấu thực thu/chi; không trộn lũy kế với số riêng quý.')
    st.caption('— / khoảng trống = chưa có dữ liệu, không phải 0. Chỉ số tài chính nghiên cứu; không thay đổi FA, định giá hoặc tín hiệu giao dịch.')
    return True
