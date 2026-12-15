from streamlit.testing.v1 import AppTest
app=AppTest.from_string('''
import streamlit as st
import pandas as pd
import min_sector_ui_v3160 as UI
import min_sector_v3160 as C
days=pd.bdate_range('2026-09-01',periods=70)
codes=['AAA','AAB','AAC','BBB','BBC','BBD']
raw=pd.DataFrame([{'Mã':c,'Ngày':day,'Giá đóng cửa':10*(1+.001*(j+1))**i,'Khối lượng khớp lệnh':1000} for j,c in enumerate(codes) for i,day in enumerate(days)])
mkt=pd.Series(100,index=days)
groups={'A':codes[:3],'B':codes[3:]}
screener=pd.DataFrame({'Mã':codes,'Score':[2,5,9,1,2,3]})
page=st.radio('Page',C.TABS,key='page')
UI.render(page,raw,mkt,'VN-Index thử nghiệm',groups,'fixture',days[-1],{'AAA':8000,'AAB':6000,'AAC':4000},{},screener,lambda c:st.session_state.update(opened=c),lambda d:d.assign(**{'Điểm FA':75,'Trạng thái FA':'Test'}),lambda *args:None)
''').run(timeout=60)
assert not app.exception,app.exception
app.selectbox(key='min_sector_focus').set_value('A').run(timeout=60)
app.number_input(key='min_sector_cap').set_value(5000).run(timeout=60)
for tab in ('Luân chuyển dòng tiền','Sức mạnh cổ phiếu','Triển vọng ngành','Tài chính & Định giá','Tổng quan ngành'):
    app.radio(key='page').set_value(tab).run(timeout=60)
    assert not app.exception,(tab,app.exception)
    assert app.selectbox(key='min_sector_focus').value=='A'
    assert app.number_input(key='min_sector_cap').value==5000
    if tab=='Sức mạnh cổ phiếu':
        assert app.dataframe[0].value['Mã'].tolist()==['AAB','AAA']
        assert app.dataframe[0].value.columns[-1]=='Trạng thái FA'
        app.button(key='min_sector_open').click().run(timeout=60)
        assert app.session_state['opened']=='AAB'
print('PASS: existing sector tabs, shared selection and cap, ranking and research link.')
