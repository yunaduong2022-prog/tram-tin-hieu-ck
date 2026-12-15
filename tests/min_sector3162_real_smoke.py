from streamlit.testing.v1 import AppTest
app=AppTest.from_string('''
import streamlit as st
import pandas as pd
import min_sector_ui_v3160 as UI
import min_sector_v3160 as C
import watchlist as W
raw=pd.read_csv(UI.DATA/'eod_prices.csv')
raw['Ngày']=pd.to_datetime(raw['Ngày'],dayfirst=True)
day=raw['Ngày'].max()
raw=raw[raw['Ngày']>=day-pd.Timedelta(days=140)]
market=raw[raw['Mã']=='VNINDEX'].set_index('Ngày')['Giá đóng cửa']
codes=raw.loc[raw['Ngày']==day,'Mã'].unique()
screener=pd.DataFrame({'Mã':codes,'Score':1})
page=st.radio('Page',C.TABS,key='page')
UI.render(page,raw,market,'VN-Index trong file',W.GROUPS,'real-smoke',day,{}, {},screener,lambda c:None,lambda d:d.assign(**{'Điểm FA':70,'Trạng thái FA':'Test adapter'}),lambda *args:None)
''').run(timeout=120)
assert not app.exception,app.exception
import pandas as pd
assert pd.to_numeric(app.dataframe[0].value['Điểm ngành'],errors='coerce').notna().any()
assert len(app.get('plotly_chart'))>=1
app.selectbox(key='min_sector_focus').set_value('BĐS Khu công nghiệp').run(timeout=120)
for tab in ('Luân chuyển dòng tiền','Sức mạnh cổ phiếu','Triển vọng ngành','Tài chính & Định giá'):
    app.radio(key='page').set_value(tab).run(timeout=120)
    assert not app.exception,(tab,app.exception)
    if tab=='Luân chuyển dòng tiền':
        assert len(app.get('plotly_chart'))>=1
        assert pd.to_numeric(app.dataframe[0].value['Động lượng RS'],errors='coerce').notna().any()
    if tab=='Tài chính & Định giá':
        assert len(app.get('plotly_chart'))>=2
        for years in (3,5):
            app.selectbox(key='min_sector_val_years').set_value(years).run(timeout=120)
            assert not app.exception,app.exception
app.selectbox(key='min_sector_focus').set_value('Bán lẻ').run(timeout=120)
assert not app.exception,app.exception
print('PASS: real EOD benchmark, rotation, all tabs, valuation history 3/5y and retail missing.')
