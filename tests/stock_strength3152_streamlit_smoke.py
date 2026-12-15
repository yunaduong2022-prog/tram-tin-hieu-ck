"""Real Streamlit reruns with synthetic EOD; no vendor calls."""
from streamlit.testing.v1 import AppTest
# Validate benchmark supplement using explicit synthetic dates and a temporary file.
import pandas as pd
from tempfile import TemporaryDirectory
from pathlib import Path
from stock_strength_v3152 import build_metrics
cols=['Mã','Ngày','Giá đóng cửa','Giá cao nhất','Giá thấp nhất','Khối lượng khớp lệnh']
days=pd.date_range('2025-01-01',periods=65)
bars=[('AAA',d,10+i*.1,11+i*.1,9+i*.1,100) for i,d in enumerate(days)]
bars += [('VNINDEX',d,100+i,101+i,99+i,100) for i,d in enumerate(days) if i!=44]
frame=pd.DataFrame(bars,columns=cols)
assert 'strength' not in build_metrics(frame,['AAA'],index_path=None)[0]['AAA']
with TemporaryDirectory() as tmp:
    path=Path(tmp)/'index.csv'
    pd.DataFrame([('VNINDEX',days[44].strftime('%d/%m/%Y'),144),('VNINDEX',days[-1].strftime('%d/%m/%Y'),9999),('VNINDEX','01/01/2030',9999)],columns=cols[:3]).to_csv(path,index=False)
    m,ok=build_metrics(frame,['AAA'],index_path=path)
    assert ok and m['AAA']['strength']==50
    assert abs(m['AAA']['rs20']-((16.4/14.4)/(164/144)))<1e-9

app=AppTest.from_string('''
import pandas as pd
import streamlit as st
import stock_tabs as old
from stock_menu_v315 import render_stats
codes=['AAA','BBB','CCC','ZZZ']
old._sector_exchange=lambda codes,asof=None:pd.DataFrame({'Mã':codes,'Ngành':['A','A','B','B'],'Sàn':['HOSE']*4,'Nhóm ngành':[('A',),('A',),('B',),('B',)],'Ngày nguồn sàn':[None]*4,'Nguồn sàn':[None]*4})
def capture(cols,rows,**kwargs):
    st.caption('ROWS '+repr([r[:6] for r in rows]))
old._dark_table=capture
old.TABS={k:lambda *args:None for k in ('Biến động giá','Phạm vi giá','Thanh khoản')}
rows=[]
for c,g,n,v in [('AAA',.002,250,100),('BBB',.03,250,500),('CCC',.01,250,200),('ZZZ',.1,30,50),('VNINDEX',.001,250,100)]:
    for i in range(250-n,250):
        p=10*(1+g)**i
        rows.append({'Mã':c,'Ngày':pd.Timestamp('2026-01-01')+pd.Timedelta(days=i),'Giá đóng cửa':p,'Giá cao nhất':p*1.02,'Giá thấp nhất':p*.98,'Khối lượng khớp lệnh':v if i==249 else 100})
render_stats(pd.DataFrame(rows),codes,{}, {'AAA','CCC'},lambda *args:None)
''').run(timeout=30)
import ast

def rows():
    assert not app.exception,app.exception
    return ast.literal_eval(next(c.value[5:] for c in app.caption if c.value.startswith('ROWS ')))
initial=rows()
assert app.selectbox(key='min315_scope').value=='Toàn bộ mã'
assert [r[1] for r in initial]==['BBB','CCC','AAA','ZZZ'],initial
assert initial[-1][0] is None and initial[-1][4] is None
scores={r[1]:r[4] for r in initial}
app.selectbox(key='min315_scope').set_value('Watchlist').run(timeout=30)
r=rows();assert [x[1] for x in r]==['CCC','AAA'] and r[0][0]==1
assert all(x[4]==scores[x[1]] for x in r)
app.selectbox(key='min315_scope').set_value('Toàn bộ mã').run(timeout=30)
app.radio(key='min315_stats_view').set_value('Thanh khoản').run(timeout=30)
assert app.selectbox(key='min3152_sort_x20').value=='x20'
assert rows()[0][1]=='BBB'
app.radio(key='min315_stats_view').set_value('Phạm vi giá').run(timeout=30)
assert app.selectbox(key='min3152_sort_toHi').value=='toHi'
assert rows()[-1][1]=='ZZZ' and rows()[-1][0] is None
app.selectbox(key='min3152_sort_toHi').set_value('strength').run(timeout=30)
assert rows()[0][1]=='BBB'
print('PASS: strength, scope, mode-specific sorting and stable global scores.')
