"""Isolated Streamlit component fixture; intentionally synthetic values, not market data."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import plotly.graph_objects as go
from stock_compact_v3021 import chart_header,responsive_figure,forecast_zones,overview,CSS
BRAND='<b>TRẠM TÍN HIỆU | MIN TRADING</b>'
METRICS=[{'label':'Giá','value':'23.10','px_chg':'+0,22%'},{'label':'P/E','value':'7,10'},{'label':'P/B','value':'1,03'},{'label':'ROE','value':'15,32%'},{'label':'Vốn hóa','value':'52.491 tỷ'}]
MA=' &nbsp; '.join(f'<b>{name}</b>&nbsp;23.75' for name in ('MA20(D)','MA20(W)','MA20(M)','MA50(D)','MA50(W)','MA50(M)','MA200(D)'))
A={'enough':True,'dir':-1,'bias':-94,'fc':{'lo':22.9,'hi':23.3,'t1':21.2,'t2':20.2,'sl':24.1},'zones':[]}
SCORE=dict(code='VRE',fa=88.6,ta=29,total=47,grade='C',tags_fa=['ROE fixture'],tags_ta=['MA20 fixture'],bank=None,system=25,status='',asof=None)

def header():
    return chart_header('VRE','CTCP Vincom Retail – tên dài kiểm tra co dòng',METRICS,BRAND,'1D O23 H23.35 L22.8 C23.10',MA)

def figure():
    f=go.Figure(go.Candlestick(x=[1,2,3],open=[24,23,23],high=[25,24,24],low=[22,22,22],close=[23,23,23.1],name='VRE'))
    for i,n in enumerate(('Ichimoku 1 · Mây Kumo (9-17-26)','Ichi 2 · Tenkan 65','Ichi 2 · Kijun 129','Bollinger','BB giữa','Hull HMA 55','MA20 KL','VNINDEX','RS vs VNINDEX','MA20 RS','MACD','Tín hiệu','RSI(14)','%K','%D')):
        f.add_scatter(x=[1,2,3],y=[23+i*.1,24+i*.1,23+i*.1],name=n)
    f.add_annotation(x=0,y=1,xref='paper',yref='paper',text=BRAND,showarrow=False)
    f.add_annotation(x=3,y=23.1,text='23.10',showarrow=False)
    f.update_layout(height=580,margin=dict(l=10,r=62,t=96,b=10),xaxis_rangeslider_visible=False)
    before=[t.to_plotly_json() for t in f.data];responsive_figure(f,BRAND)
    assert before==[t.to_plotly_json() for t in f.data];assert len(f.layout.annotations)==1
    return f

def app():
    import streamlit as st
    from unittest.mock import patch
    import vip_score_bridge as V
    st.set_page_config(layout='wide',initial_sidebar_state='expanded')
    st.sidebar.write('Kiểm tra sidebar')
    st.html(CSS)
    left,right=st.columns([2.2,1])
    with left:
        st.html(header());st.plotly_chart(figure(),config={'displayModeBar':True},use_container_width=True)
    with right:
        # Exercise the exact production renderer, with controlled input scores.
        with patch.object(V,'compute_vip_scores',return_value=SCORE), patch('bds_fa_eod.detail',return_value='Fixture detail'):
            V.render_vip_scores('VRE',None,None,None,None,key='fixture',mode='stock_side')
        st.html(forecast_zones(A,23.1,'Ngày'));st.html(overview(A,None,lambda w:'—','GIẢM',40.4,'Ngày'))

if __name__=='__main__':app()
