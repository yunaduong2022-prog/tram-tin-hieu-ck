"""Exercise the actual six-tab workspace, including period and industry interactions."""
from streamlit.testing.v1 import AppTest
import pandas as pd
import json
app=AppTest.from_string('''
import streamlit as st
import pandas as pd
import min_sector_ui_v3160 as UI
import min_sector_v3160 as C
days=pd.bdate_range('2026-06-01',periods=125)
# Synthetic codes must never overlap with real listings or sector additions.
codes=['TSTAAA','TSTAAB','TSTAAC','TSTBBB','TSTBBC','TSTBBD']
raw=pd.DataFrame([{'Mã':c,'Ngày':day,'Giá đóng cửa':10*(1+.001*(j+1))**i,'Khối lượng khớp lệnh':1000*(j+1)} for j,c in enumerate(codes) for i,day in enumerate(days)])
mkt=pd.Series(100,index=days)
groups={'A':codes[:3],'B':codes[3:]}
screener=pd.DataFrame({'Mã':codes,'Score':[2,5,9,1,2,3]})
page=st.radio('Page',C.TABS,index=1,key='page')
UI.render(page,raw,mkt,'VN-Index thử nghiệm',groups,'fixture3163',days[-1],{c:6000 for c in codes},{},screener,lambda c:st.session_state.update(opened=c),lambda d:d.assign(**{'Điểm FA':75,'Trạng thái FA':'Test'}),lambda *args:None)
''').run(timeout=120)
assert not app.exception,app.exception
assert app.session_state['min_sector_cap']==0
assert not any(x.key=='min_sector_lead_custom_cap' for x in app.number_input)
for n in (1,5,20,60):
    app.radio(key='min_sector_lead_period').set_value(n).run(timeout=120)
    assert not app.exception,app.exception
    sector_labels=[x.label.removeprefix('✓ ') for x in app.button if x.key and x.key.startswith('min_sector_direct_')]
    assert sector_labels==['**B**','**A**'],sector_labels
    assert not any(x.label=='Bảng xếp hạng · số liệu đối chiếu' for x in app.expander)
    assert all(f'**{h}**' in [x.value for x in app.markdown] for h in ('#','Ngành','% kỳ','RS kỳ','GTGD TB (tỷ)','GTGD tăng (%)','Tỷ trọng rổ (%)'))
    tickers=[x.label for x in app.button if x.key and x.key.startswith('min_sector_stock_direct_')]
    assert tickers==['**TSTBBD**','**TSTBBC**','**TSTBBB**'],tickers
    rendered=[x.value for x in app.markdown]
    assert all(f'**{h}**' in rendered for h in ('Mã','Giá','VH (tỷ)','% kỳ','RS kỳ','GTGD TB (tỷ)','Leader')),rendered
    assert ('**% phiên**' in rendered)==(n!=1),rendered
    assert ':orange[**★**]' in rendered,rendered
    assert len(app.get('plotly_chart'))>=1
    spec=json.loads(app.get('plotly_chart')[0].proto.spec)
    assert all(t['type']==('bar' if n==1 else 'scatter') for t in spec['data']),spec
    assert '**Tên**' not in rendered
    expected=100*(1.006**n-1)
    assert f':green[{expected:+,.2f}%]' in rendered,rendered
    assert f':green[{expected:+,.2f}]' in rendered,rendered
    assert f'{10*1.006**124:,.2f}' in rendered,rendered
    assert '6,000.00' in rendered,rendered
    gtgd=sum(10*1.006**i*6000/1e6 for i in range(125-n,125))/n
    assert f'{gtgd:,.2f}' in rendered,rendered
# Both table modes retain the seven primary columns. Detail adds wave and coverage.
app.radio(key='min_sector_lead_sector_display').set_value('Chi tiết').run(timeout=120)
assert not app.exception,app.exception
assert all(f'**{h}**' in [x.value for x in app.markdown] for h in ('Dẫn sóng','Độ phủ','Tỷ trọng rổ (%)'))
sector_labels=[x.label.removeprefix('✓ ') for x in app.button if x.key and x.key.startswith('min_sector_direct_')]
assert sector_labels==['**B**','**A**'],sector_labels
app.radio(key='min_sector_lead_sector_display').set_value('Gọn').run(timeout=120)
assert not app.exception,app.exception
app.radio(key='min_sector_lead_display').set_value('Chi tiết').run(timeout=120)
assert not app.exception,app.exception
assert '**GTGD TB (tỷ)**' in [x.value for x in app.markdown]
assert not any('Bảng cổ phiếu · số liệu đối chiếu'==x.label for x in app.expander)
app.radio(key='min_sector_lead_display').set_value('Gọn').run(timeout=120)
assert not app.exception,app.exception
app.selectbox(key='min_sector_cap_preset_lead').set_value(10000).run(timeout=120)
assert not app.exception,app.exception
assert app.session_state['min_sector_cap']==10000
assert not any(x.key=='min_sector_lead_custom_cap' for x in app.number_input)
app.selectbox(key='min_sector_cap_preset_lead').set_value('custom').run(timeout=120)
assert app.number_input(key='min_sector_lead_custom_cap').value==10000
app.number_input(key='min_sector_lead_custom_cap').set_value(0).run(timeout=120)
assert not app.exception,app.exception
# Exercise the real controls (not the obsolete fallback dropdown).
sector_a=next(x for x in app.button if x.key and x.key.startswith('min_sector_direct_') and '**A**' in x.label)
sector_a.click().run(timeout=120)
assert not app.exception,app.exception
assert app.session_state['_min_sector_focus_saved']=='A'
assert app.session_state['min_sector_focus']=='A'
assert next(x.label for x in app.button if x.key and x.key.startswith('min_sector_stock_direct_'))=='**TSTAAC**'
assert not any(x.key and x.key.startswith('min_sector_lead_pick_') for x in app.selectbox)
# Switch to another group and back, checking the active name and stock panel.
sector_b=next(x for x in app.button if x.key and x.key.startswith('min_sector_direct_') and '**B**' in x.label)
sector_b.click().run(timeout=120)
assert not app.exception,app.exception
assert app.session_state['_min_sector_focus_saved']=='B'
assert next(x.label for x in app.button if x.key and x.key.startswith('min_sector_stock_direct_'))=='**TSTBBD**'
next(x for x in app.button if x.key and x.key.startswith('min_sector_direct_') and '**A**' in x.label).click().run(timeout=120)
assert not app.exception,app.exception
assert app.session_state['_min_sector_focus_saved']=='A'
next(x for x in app.button if x.key and x.key.startswith('min_sector_stock_direct_') and '**TSTAAC**' in x.label).click().run(timeout=120)
assert not app.exception,app.exception
assert app.session_state['opened']=='TSTAAC'
app.radio(key='page').set_value('Sức mạnh cổ phiếu').run(timeout=120)
assert not app.exception,app.exception
assert app.selectbox(key='min_sector_focus').value=='A'
assert app.selectbox(key='min_sector_period').value==60
assert app.number_input(key='min_sector_cap').value==0
app.number_input(key='min_sector_cap').set_value(5000).run(timeout=120)
app.radio(key='page').set_value('Dòng dẫn sóng').run(timeout=120)
assert not app.exception,app.exception
assert app.radio(key='min_sector_lead_period').value==60
assert app.selectbox(key='min_sector_cap_preset_lead').value==5000
assert app.session_state['min_sector_cap']==5000
print('PASS: leader workflow, four periods, same-period ranking, comparison chart, selection, Research link, shared filters.')
