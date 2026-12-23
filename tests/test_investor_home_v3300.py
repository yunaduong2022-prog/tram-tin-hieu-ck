import unittest
import importlib.util
from pathlib import Path
import pandas as pd
import investor_home_v3300 as h

class HomeTests(unittest.TestCase):
    def setUp(self):
        self.days=pd.bdate_range('2025-12-01',periods=253)
        self.raw=pd.DataFrame([{h.CODE:c,h.DAY:d,h.CLOSE:p,h.VOL:100000} for i,d in enumerate(self.days) for c,p in [('AAA',10+i*.01),('BBB',20-i*.01),('CCC',10.)]])
        self.idx=pd.DataFrame({h.CODE:'VNINDEX',h.DAY:self.days,h.CLOSE:1000+pd.Series(range(253))})
    def calc(self):return h.calculate(self.raw,self.idx,['AAA','BBB','CCC'],self.days[-1])
    def test_complete(self):
        r=self.calc();self.assertEqual(r['breadth'],(1,1,1,3));self.assertEqual(r['ma'][200],(1,3));self.assertEqual(r['extremes'],(1,1,3));self.assertEqual(r['index']['VNINDEX'][0],1252);self.assertAlmostEqual(r['liquidity'][0],4);self.assertEqual(r['liquidity'][3],3)
    def test_stale_symbol(self):
        self.raw=self.raw[~((self.raw[h.CODE]=='AAA') & (self.raw[h.DAY]==self.days[-1]))];r=self.calc();self.assertEqual(r['coverage'],2);self.assertEqual(r['breadth'],(0,1,1,2));self.assertEqual(r['ma'][20],(0,2));self.assertEqual(r['liquidity'][3],2)
    def test_missing_previous(self):
        self.raw=self.raw[~((self.raw[h.CODE]=='AAA') & (self.raw[h.DAY]==self.days[-2]))];r=self.calc();self.assertEqual(r['coverage'],3);self.assertEqual(r['breadth'][3],2);self.assertEqual(r['ma'][20][1],2)
    def test_missing_volume(self):
        self.raw[h.VOL]=float('nan');self.assertIsNone(self.calc()['liquidity'])
    def test_zero_volume(self):
        self.raw[h.VOL]=0;r=self.calc();self.assertEqual(r['liquidity'][:3],(0,0,None))
    def test_no_index_proxy(self):
        self.idx=pd.DataFrame();r=self.calc();self.assertEqual(r['index'],{});self.assertTrue(r['history'].empty)
    def test_stale_index(self):
        self.idx=self.idx.iloc[:-1];self.assertNotIn('VNINDEX',self.calc()['index'])
    def test_conflicting_duplicate(self):
        row=self.raw.iloc[[-3]].copy();row[h.CLOSE]=999;self.raw=pd.concat([self.raw,row]);self.assertEqual(self.calc()['coverage'],2)
    def test_readonly(self):
        before=self.raw.copy(deep=True);self.calc();pd.testing.assert_frame_equal(before,self.raw)
    def test_short_history(self):
        self.raw=self.raw[self.raw[h.DAY]>=self.days[-5]];r=self.calc();self.assertEqual(r['ma'][20],(0,0));self.assertIsNone(r['extremes']);self.assertIsNone(r['liquidity'])
    def test_navigation(self):
        class ST:session_state={'min3300_home_context':('Thị trường','Tổng quan'),'other':True}
        calls=[];h.navigation(ST,lambda a,b:calls.append((a,b)),'Ngành','Tổng quan ngành');self.assertEqual(calls,[('Ngành','Tổng quan ngành')]);self.assertEqual(ST.session_state,{'other':True})
    @unittest.skipUnless(importlib.util.find_spec('streamlit'),'requires Streamlit UI')
    def test_streamlit_render(self):
        from streamlit.testing.v1 import AppTest
        a=AppTest.from_string("""import streamlit as st
import pandas as pd
import investor_home_v3300 as h
days=pd.bdate_range('2025-01-01',periods=253)
r=pd.DataFrame([{h.CODE:c,h.DAY:d,h.CLOSE:10+i*.01,h.VOL:100} for i,d in enumerate(days) for c in ['AAA','VNINDEX']])
h.read_index=lambda raw:(raw,'synthetic test')
def goto(main,sub): st.session_state['target']=(main,sub)
def open_symbol(c): st.session_state['symbol']=c
h.render(st,r,['AAA'],days[-1],False,True,goto,open_symbol,True)
""").run(timeout=30)
        self.assertFalse(a.exception)
        a.selectbox(key='min3300_symbol').select('AAA').run()
        a.button(key='min3300_open').click().run()
        self.assertFalse(a.exception);self.assertEqual(a.session_state['symbol'],'AAA')
    def test_route_marker(self):
        a=(Path(__file__).resolve().parents[1]/'app.py').read_text(encoding='utf-8-sig');self.assertEqual(a.count('MIN_INVESTOR_HOME_V3300'),1);self.assertIn('return page_stock()',a);self.assertIn('return MO.render(raw, DATA_KEY',a)

if __name__=='__main__':unittest.main()
