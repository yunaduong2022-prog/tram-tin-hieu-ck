"""Standalone local preview using the same UI and computation as the main app."""
from pathlib import Path
import pandas as pd
import streamlit as st
import sector_preview_v33181b28 as P
import sector_preview_ui_v33181b28 as UI
st.set_page_config(page_title='MIN · B28 xem trước',layout='wide')
st.title('TRẠM TÍN HIỆU | Min Chứng Khoán')
doc=P.configured(st)
if doc is None:
    st.info('Chạy trên localhost với snapshot nội bộ theo README.');st.stop()
@st.cache_data(show_spinner=False)
def prices(path,revision):
    x=pd.read_csv(path,usecols=['Mã','Ngày','Giá đóng cửa','Khối lượng khớp lệnh'])
    x['Ngày']=pd.to_datetime(x['Ngày'],dayfirst=True,errors='coerce')
    return x
path=P.ROOT/'data/eod_prices.csv'
raw=prices(str(path),path.stat().st_mtime_ns);asof=raw['Ngày'].max();openable=set(raw['Mã'].astype(str))&set(P.catalog(doc)['rows'])
ss=st.session_state
if 'b28_demo_pending' in ss:ss['b28_demo_page']=ss.pop('b28_demo_pending')
def goto(main,sub=None):ss['b28_demo_pending']=main;st.rerun()
def open_symbol(code):ss['b28_demo_pending']='Cổ phiếu';ss['b28_demo_code_pending']=code;st.rerun()
page=st.radio('Trang',['Trang chủ','Ngành','Cổ phiếu'],horizontal=True,key='b28_demo_page')
if page=='Trang chủ':UI.home(st,doc,raw,asof,goto,open_symbol,openable)
elif page=='Ngành':UI.sectors(st,doc,raw,asof,open_symbol,openable)
else:
    symbols=sorted(P.catalog(doc)['rows']);pending=ss.pop('b28_demo_code_pending',None)
    if pending in symbols:ss['b28_demo_code']=pending
    code=st.selectbox('Mã cổ phiếu',symbols,key='b28_demo_code');UI.stock(st,doc,raw,asof,code,goto)
