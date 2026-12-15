from streamlit.testing.v1 import AppTest
app=AppTest.from_string('''
import pandas as pd
import streamlit as st
import stock_tabs as old
from stock_menu_v315 import render_stats
codes=['AAA','BBB','CCC']
old._sector_exchange=lambda codes,asof=None:pd.DataFrame({'Mã':codes,'Ngành':['A','A','B'],'Sàn':['HOSE']*3,'Nhóm ngành':[('A',),('A',),('B',)],'Ngày nguồn sàn':[None]*3,'Nguồn sàn':[None]*3})
old._dark_table=lambda cols,rows,**kw:st.caption('ROWS '+repr([r[:6] for r in rows]))
old.TABS={k:lambda *args:None for k in ('Biến động giá','Phạm vi giá','Thanh khoản')}
rows=[]
for c,g,v in [('AAA',.001,1000),('BBB',.006,1000000),('CCC',.003,1000000),('VNINDEX',.001,100000)]:
    for i in range(250):
        p=20*(1+g)**i
        rows.append({'Mã':c,'Ngày':pd.Timestamp('2025-01-01')+pd.Timedelta(days=i),'Giá đóng cửa':p,'Giá cao nhất':p*1.02,'Giá thấp nhất':p*.98,'Khối lượng khớp lệnh':v})
render_stats(pd.DataFrame(rows),codes,{}, {'AAA','CCC'},lambda *args:None,audit={'research':codes,'stale':[],'excluded':[],'unloaded':[]})
''').run(timeout=45)
import ast
def rows():
    assert not app.exception, app.exception
    return ast.literal_eval(next(c.value[5:] for c in app.caption if c.value.startswith('ROWS ')))
initial=rows();assert initial[0][1]=='BBB'
app.selectbox(key='min3153_liq').set_value(5).run(timeout=45)
assert all(r[1]!='AAA' for r in rows())
for metric in ('breakout','leader','strength'):
    app.selectbox(key='min3152_sort_strength').set_value(metric).run(timeout=45)
    assert len(rows())==2
print('PASS: V3153 profiles and liquidity UI')
