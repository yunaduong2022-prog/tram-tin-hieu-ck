import json,tempfile,unittest,importlib.util
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import pandas as pd
import investor_integration_v3306 as m
from hose_report_daily import summarize
D=pd.bdate_range('2026-11-26',periods=20)
URL='https://cafef.vn/report.pdf'
class Integration(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def write(self,folder,dt,r):
        p=self.root/'data'/folder/(dt.strftime('%Y-%m-%d')+'.json');p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(r),encoding='utf8')
    def foreign(self,dt,b=2000000000,s=1000000000,**kw):
        obj=dict(schema=1,date=dt.strftime('%Y-%m-%d'),market='HOSE',foreign=dict(source='CafeF GDNuocNgoai',buy=b,sell=s,net=b-s,trade_value=10000000000,trade_volume=10000))
        obj.update(kw);self.write('cafef_market_daily',dt,obj)
    def prop(self,dt):
        r=summarize(dt.strftime('%Y-%m-%d'),[('AAA',3000000,1000000,5000000,3000000)],[3000000,1000000,5000000,3000000],URL)
        self.write('hose_proprietary_daily',dt,r)
    def test_twenty(self):
        for dt in D:self.foreign(dt);self.prop(dt)
        a=m.flow_window(D,D[-1],'foreign',self.root);b=m.flow_window(D,D[-1],'proprietary',self.root)
        self.assertEqual((a['today'],a['total'],a['coverage']),(1,20,20));self.assertEqual((b['today'],b['total'],b['coverage']),(4,80,20));self.assertIn('thỏa thuận',b['scope'])
    def test_missing_today(self):
        for dt in D[:-1]:self.foreign(dt)
        a=m.flow_window(D,D[-1],'foreign',self.root);self.assertIsNone(a['today']);self.assertIsNone(a['total']);self.assertEqual(a['latest_date'],D[-2]);self.assertEqual(a['coverage'],19);self.assertIsNone(a['history'][-1][1])
    def test_missing_calendar(self):
        for dt in D:self.foreign(dt)
        self.assertIsNone(m.flow_window(D[:-1],D[-1],'foreign',self.root)['total'])
    def test_zero_wrong_date(self):
        self.foreign(D[-1],b=0,s=0);self.assertEqual(m.flow_window(D,D[-1],'foreign',self.root)['today'],0)
        self.foreign(D[-1],date='2026-01-01');self.assertIsNone(m.flow_window(D,D[-1],'foreign',self.root)['today'])
    def test_bad_report(self):
        self.prop(D[-1]);p=self.root/'data/hose_proprietary_daily'/(D[-1].strftime('%Y-%m-%d')+'.json');r=json.loads(p.read_text());r['detail_reconciled']=False;p.write_text(json.dumps(r));self.assertIsNone(m.flow_value(self.root,D[-1],'proprietary'))
    def test_global(self):
        raw=[dict(symbol='^DJI',ok=True,days=['2026-12-21','2026-12-22','2026-12-24'],points=[100,110,500]),dict(symbol='^VIX',ok=False)]
        q=m.global_quotes((raw,'test'),pd.Timestamp('2026-12-23'));self.assertEqual(len(q),1);self.assertEqual(q[0]['value'],110);self.assertAlmostEqual(q[0]['pct'],10);self.assertEqual(q[0]['date'],pd.Timestamp('2026-12-22'))
    def test_bad_global(self):
        for points in ([100,float('nan')],[100,0],[100,True],[100]):
            self.assertFalse(m.global_quotes(([dict(symbol='^DJI',ok=True,days=['2026-12-21','2026-12-22'],points=points)],'test'),'2026-12-23'))
    def test_calendar(self):
        q=m.upcoming(datetime(2026,12,23,tzinfo=ZoneInfo('Asia/Ho_Chi_Minh')));self.assertEqual(len(q),6)
        self.assertEqual(q[2][0].strftime('%d/%m %H:%M'),'13/01 20:30');self.assertEqual(q[4][0].strftime('%d/%m %H:%M'),'28/01 02:00');self.assertEqual(q[5][0].strftime('%d/%m %H:%M'),'18/03 01:00')
        self.assertFalse(m.upcoming(datetime(2028,1,1,tzinfo=ZoneInfo('Asia/Ho_Chi_Minh'))))
    def test_spark_missing(self):
        f=m.spark([(D[0],1),(D[1],None),(D[2],-1)],True,bars=True);self.assertIsNone(f.data[0].y[1])
    def test_route_and_source(self):
        p=Path(__file__).resolve().parents[1];s=(p/'app.py').read_text(encoding='utf-8-sig');self.assertIn('international_loader=UOM._fetch_all',s);self.assertIn('MVN.render(UOM.render',s);self.assertIn('return render_foreign_market(st, FF.render, lambda: page_stock_group_v315("Dòng tiền"))',s);self.assertIn('return PMD.render_from_index()',s)
    @unittest.skipUnless(importlib.util.find_spec('streamlit'),'requires Streamlit')
    def test_ui_international(self):
        from streamlit.testing.v1 import AppTest
        a=AppTest.from_string("""import streamlit as st
import pandas as pd
import investor_home_v3300 as h
x=pd.bdate_range('2026-01-01',periods=252)
r=pd.DataFrame([{h.CODE:c,h.DAY:day,h.CLOSE:100+i,h.VOL:1000} for i,day in enumerate(x) for c in ['AAA','VNINDEX']])
h.read_index=lambda raw:(raw,'fixture')
def quotes():
 return ([dict(symbol='^DJI',ok=True,days=['2026-01-02','2026-01-05'],points=[100,110])],'fixture')
with st.container(key='min3300-home'):
 h.render(st,r,['AAA'],x[-1],False,True,lambda a,b:st.session_state.update(target=(a,b)),lambda c:None,True,index_loader=lambda:r,international_loader=quotes)
""").run(timeout=30)
        self.assertFalse(a.exception)
        self.assertIn('Dow Jones',' '.join(x.value for x in a.markdown))
        a.button(key='min3306_international').click().run(timeout=30)
        self.assertFalse(a.exception);self.assertEqual(a.session_state['target'],('Vĩ mô',None));self.assertIn(a.query_params['mvn_section'],('Quốc tế',['Quốc tế']))
if __name__=='__main__':unittest.main()
