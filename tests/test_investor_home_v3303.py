import unittest, importlib.util
import pandas as pd
from pathlib import Path
import investor_home_v3300 as h
import investor_dashboard_v3303 as d
class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.days=pd.bdate_range('2025-01-01',periods=260)
        self.raw=pd.DataFrame([{h.CODE:c,h.DAY:day,h.CLOSE:p,h.VOL:v} for i,day in enumerate(self.days) for c,p,v in [('AAA',10+i*.01,5000),('BBB',20-i*.01,1000),('CCC',10.,100),('VNINDEX',1600+i,0)]])
        self.codes=['AAA','BBB','CCC'];self.r=h.calculate(self.raw,self.raw,self.codes,self.days[-1])
    def test_band(self):self.assertEqual([d.band(p) for p in [0,29.99,30,60,60.01,100]],['weak','weak','neutral','neutral','strong','strong'])
    def test_axis(self):
        r=d.price_range(pd.Series([1600,1650,1700]));self.assertGreater(r[0],0);self.assertLess(r[0],1600);self.assertGreater(r[1],1700)
    def test_constant(self):self.assertLess(d.price_range(pd.Series([1600,1600]))[0],1600)
    def test_empty_axis(self):self.assertIsNone(d.price_range(pd.Series([float('nan'),float('inf')])))
    def test_periods(self):
        for k,n in d.PERIODS.items():self.assertEqual(len(d.history(self.raw,self.days[-1],k)),n)
    def test_no_future(self):self.assertEqual(d.history(self.raw,self.days[-3],'1T').index[-1],self.days[-3])
    def test_no_proxy(self):self.assertTrue(d.history(self.raw[self.raw[h.CODE]!='VNINDEX'],self.days[-1],'3T').empty)
    def test_canonical_vietnamese(self):
        s=d.canonical_index(self.raw,self.days[-2]);self.assertEqual(s.index[-1],self.days[-2]);self.assertEqual(s.iloc[-1],1858)
    def test_canonical_datetime_index(self):
        x=pd.DataFrame({'Close':[1600,1601]},index=self.days[:2]);s=d.canonical_index(x,self.days[-1]);self.assertEqual(s.tolist(),[1600,1601])
    def test_canonical_missing(self):self.assertTrue(d.canonical_index(pd.DataFrame({'Close':[1]}),self.days[-1]).empty)
    def test_canonical_duplicate(self):
        x=pd.DataFrame({'Close':[1600,1700]},index=[self.days[0]]*2);self.assertTrue(d.canonical_index(x,self.days[-1]).empty)
    def test_canonical_no_proxy(self):self.assertTrue(d.canonical_index(self.raw[self.raw[h.CODE]!='VNINDEX'],self.days[-1]).empty)
    def test_chart(self):
        s=d.history(self.raw,self.days[-1],'3T');f=d.chart(s,True);self.assertGreater(f.layout.yaxis.range[0],0);self.assertEqual(len(f.data[0].y),63);self.assertFalse(f.data[0].connectgaps)
    def test_escape(self):self.assertEqual(d.esc('<x>'),'&lt;x&gt;')
    def test_readonly(self):
        x=self.raw.copy(deep=True);d.canonical_index(self.raw,self.days[-1]);d.history(self.raw,self.days[-1],'3T');pd.testing.assert_frame_equal(x,self.raw)
    def test_route_contract(self):
        s=(Path(__file__).resolve().parents[1]/'app.py').read_text(encoding='utf-8-sig');self.assertIn('index_loader=lambda: VV.index_daily(raw)',s);self.assertIn('heatmap=lambda: _fp288_view(res_df, market=True)',s);self.assertIn('return VV.render(raw, DATA_KEY)',s);self.assertIn('return MO.render(raw, DATA_KEY',s)
    @unittest.skipUnless(importlib.util.find_spec('streamlit'),'requires Streamlit')
    def test_ui(self):
        from streamlit.testing.v1 import AppTest
        a=AppTest.from_string('''import streamlit as st
import pandas as pd
import investor_home_v3300 as h
x=pd.bdate_range('2025-01-01',periods=260)
r=pd.DataFrame([{h.CODE:c,h.DAY:day,h.CLOSE:100+i,h.VOL:1000} for i,day in enumerate(x) for c in ['AAA','BBB','CCC','VNINDEX']])
h.read_index=lambda raw:(raw,'fixture')
with st.container(key='min3300-home'):
 h.render(st,r,['AAA','BBB','CCC'],x[-1],False,True,lambda a,b:st.session_state.update(target=(a,b)),lambda c:st.session_state.update(symbol=c),True,index_loader=lambda:r,heatmap=lambda:st.write('NATIVE_HEATMAP_TEST'))
''').run(timeout=30)
        self.assertFalse(a.exception);self.assertTrue(any('NATIVE_HEATMAP_TEST' in x.value for x in a.markdown));a.radio(key='min3303_period').set_value('1N').run(timeout=30);self.assertFalse(a.exception)
        a.button(key='min3300_market').click().run();self.assertEqual(a.session_state['target'],('Thị trường','Nhận định VNINDEX'));a.button(key='min3303_foreign').click().run();self.assertEqual(a.session_state['target'],('Thị trường','Dòng tiền khối ngoại'))
        a.selectbox(key='min3300_symbol').select('AAA').run();a.button(key='min3300_open').click().run();self.assertEqual(a.session_state['symbol'],'AAA');self.assertFalse(a.exception)
if __name__=='__main__':unittest.main()
