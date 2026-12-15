"""Exercise the actual six-tab workspace, including period and industry interactions."""
from streamlit.testing.v1 import AppTest
import pandas as pd
app=AppTest.from_string('''
import streamlit as st
import pandas as pd
import min_sector_ui_v3160 as UI
import min_sector_v3160 as C
days=pd.bdate_range('2026-06-01',periods=125)
codes=['AAA','AAB','AAC','BBB','BBC','BBD']
raw=pd.DataFrame([{'Mã':c,'Ngày':day,'Giá đóng cửa':10*(1+.001*(j+1))**i,'Khối lượng khớp lệnh':1000*(j+1)} for j,c in enumerate(codes) for i,day in enumerate(days)])
mkt=pd.Series(100,index=days)
groups={'A':codes[:3],'B':codes[3:]}
screener=pd.DataFrame({'Mã':codes,'Score':[2,5,9,1,2,3]})
page=st.radio('Page',C.TABS,index=1,key='page')
UI.render(page,raw,mkt,'VN-Index thử nghiệm',groups,'fixture3163',days[-1],{c:6000 for c in codes},{},screener,lambda c:st.session_state.update(opened=c),lambda d:d.assign(**{'Điểm FA':75,'Trạng thái FA':'Test'}),lambda *args:None)
''').run(timeout=120)
assert not app.exception,app.exception
for n in (1,5,20,60):
    app.selectbox(key='min_sector_period').set_value(n).run(timeout=120)
    assert not app.exception,app.exception
    assert app.dataframe[0].value.iloc[0]['Ngành']=='B'
    t=next(x.value for x in app.dataframe if 'Leader' in x.value.columns)
    assert t.iloc[0]['Mã']=='BBD',t
    assert len(app.get('plotly_chart'))>=1
    assert abs(float(t.iloc[0]['% kỳ'])-100*(1.006**n-1))<.02
pick=next(x for x in app.selectbox if x.key.startswith('min_sector_lead_pick_'))
pick.set_value('A').run(timeout=120)
assert not app.exception,app.exception
assert next(x.value for x in app.dataframe if 'Leader' in x.value.columns).iloc[0]['Mã']=='AAC'
app.button(key='min_sector_lead_open').click().run(timeout=120)
assert app.session_state['opened']=='AAC'
app.radio(key='page').set_value('Sức mạnh cổ phiếu').run(timeout=120)
assert not app.exception,app.exception
assert app.selectbox(key='min_sector_focus').value=='A'
assert app.selectbox(key='min_sector_period').value==60
print('PASS: leader workflow, four periods, same-period ranking, comparison chart, selection, Research link, shared filters.')
