from streamlit.testing.v1 import AppTest
import ast
app=AppTest.from_string('''
import pandas as pd
import streamlit as st
import stock_tabs as old
from stock_menu_v315 import render_stats
codes=['AAA','BBB','CCC','DDD']
old._sector_exchange=lambda codes,asof=None:pd.DataFrame({'Mã':codes,'Ngành':['A','A','B','B'],'Sàn':['HOSE']*4,'Nhóm ngành':[('A',),('A',),('B',),('B',)],'Ngày nguồn sàn':[None]*4,'Nguồn sàn':[None]*4})
old._dark_table=lambda cols,rows,**kw:st.caption('ROWS '+repr([r[:7] for r in rows]))
old.TABS={k:lambda *args:None for k in ('Biến động giá','Phạm vi giá','Thanh khoản')}
rows=[]
for c,g in [('AAA',.001),('BBB',.006),('CCC',.003),('DDD',.002),('VNINDEX',.001)]:
    for i in range(250):
        p=20*(1+g)**i
        rows.append({'Mã':c,'Ngày':pd.Timestamp('2025-01-01')+pd.Timedelta(days=i),'Giá đóng cửa':p,'Giá cao nhất':p*1.02,'Giá thấp nhất':p*.98,'Khối lượng khớp lệnh':1000000})
cap_records={'AAA':{'cap':5000,'kind':'estimate'},'BBB':{'cap':20000,'kind':'snapshot'},'CCC':{'cap':4999.9,'kind':'estimate'}}
render_stats(pd.DataFrame(rows),codes,{}, {'AAA','CCC'},lambda *args:None,cap_records=cap_records)
''').run(timeout=45)
def rows():
    assert not app.exception, app.exception
    return ast.literal_eval(next(c.value[5:] for c in app.caption if c.value.startswith('ROWS ')))
initial=rows();scores={r[1]:r[5] for r in initial};assert len(initial)==4
app.selectbox(key='min3154_cap_mode').set_value(5000).run(timeout=45)
r=rows();assert {x[1] for x in r}=={'AAA','BBB'} and all(x[5]==scores[x[1]] for x in r)
assert next(x for x in r if x[1]=='BBB')[4]==[20000,True]
app.selectbox(key='min3152_sort_strength').set_value('cap_low').run(timeout=45)
assert [x[1] for x in rows()]==['AAA','BBB']
app.selectbox(key='min3154_cap_mode').set_value('custom').run(timeout=45)
app.number_input(key='min3154_cap_min').set_value(5000.).run(timeout=45)
app.number_input(key='min3154_cap_max').set_value(10000.).run(timeout=45)
assert [x[1] for x in rows()]==['AAA']
for mode in ('Phạm vi giá','Thanh khoản'):
    app.radio(key='min315_stats_view').set_value(mode).run(timeout=45)
    assert [x[1] for x in rows()]==['AAA']
print('PASS: cap presets, custom bounds, global scores, mode switching, source flags')
