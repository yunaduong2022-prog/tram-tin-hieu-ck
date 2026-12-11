import unittest,sys,importlib.util
from pathlib import Path
from datetime import date
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from stock_trading_context_v3111 import *
from stock_sector_context_v312 import seasonality
from stock_navigation_v311 import horizon_views

def bar(c=10,h=11,l=9,v=100):return {H:h,L:l,C:c,V:v}
class Context3111(unittest.TestCase):
    def test_near_resistance(self):
        x=price_context([bar() for _ in range(30)]+[bar(10.8,11.2,10,200)])
        self.assertEqual(x['status'],'near_resistance');self.assertEqual(x['resistance'],11);self.assertEqual(x['range_low'],9)
        self.assertIn('không mua đuổi',short_note(x))
    def test_breakout_and_volume(self):
        for v,state in [(200,'breakout'),(100,'above_unconfirmed'),(None,'above_unconfirmed')]:
            x=price_context([bar() for _ in range(30)]+[bar(11.5,11.7,10,v)])
            self.assertEqual(x['status'],state);self.assertEqual(x['resistance'],11)
    def test_retest_breakdown_extended(self):
        b=[bar() for _ in range(30)]
        self.assertEqual(price_context(b+[bar(11.5,11.7,10,200),bar(11.1,11.5,10.9)])['status'],'retest')
        self.assertEqual(price_context(b+[bar(7.5,9,7)])['status'],'breakdown')
        self.assertEqual(price_context(b+[bar(16,17,10,200)])['status'],'extended')
    def test_missing_and_invalid(self):
        self.assertIsNone(price_context([bar()]*21));self.assertIsNone(price_context([bar()]*30+[bar(15)]))
        self.assertIsNone(price_context([bar(10,10,10)]*30))
    def test_confirmed_swing(self):
        b=[bar() for _ in range(30)];b[-10]=bar(10,12,9);b[-5]=bar(10,11.5,9)
        self.assertEqual(price_context(b+[bar(11.1,11.2,10)])['resistance'],11.5)
    def test_horizon_active_and_near(self):
        f={k:dict(enough=True,dir=1) for k in 'DWM'};p=dict(state='BASE_HL',entry=10,stop=9,close=10.2)
        self.assertEqual(horizon_views(f,{},p)['Ngắn hạn'][0],'CÓ THỂ TRADING')
        v=horizon_views(f,{},p,price_ctx={'status':'near_resistance'})['Ngắn hạn'];self.assertEqual(v[:2],('CÓ THỂ TRADING','amber'));self.assertIn('không mua đuổi',v[2])
        self.assertEqual(horizon_views(f,{},p,price_ctx={'status':'breakdown'})['Ngắn hạn'][0],'HẠN CHẾ TRADING')
        self.assertEqual(horizon_views(f,{},p,fresh=False,price_ctx={'status':'near_resistance'})['Ngắn hạn'][0],'CHƯA ĐỦ DỮ LIỆU')
    def test_seasonality(self):
        r=[]
        for y in range(2021,2026):
            for q,v in enumerate([10,20,40,30],1):
                stamp=date(y+1,2,1) if q==4 else date(y,q*3+1,1)
                r.append(dict(period=f'{y}-Q{q}',published=str(stamp),parent_profit_vnd=v))
        out=seasonality(r,date(2026,12,11));self.assertEqual(len(out),5);self.assertEqual(out[-1]['h2'],70);self.assertEqual(out[-1]['q4'],30);self.assertEqual(out[-1]['peak'],3)
        self.assertEqual(len(seasonality(r,date(2026,1,1))),4)
        r[-1]['parent_profit_vnd']=-1;self.assertEqual(len(seasonality(r,date(2026,12,11))),4)
        r.pop();self.assertEqual(len(seasonality(r,date(2026,12,11))),4)
    @unittest.skipUnless(importlib.util.find_spec('streamlit') and importlib.util.find_spec('pandas'),'requires Streamlit/pandas')
    def test_render(self):
        from streamlit.testing.v1 import AppTest
        a=AppTest.from_string('''import streamlit as st
import pandas as pd
from stock_navigation_v311 import render_views
from stock_sector_context_v312 import render_sector_context
from stock_trading_context_v3111 import H,L,C,V
from datetime import date
g=pd.DataFrame([{H:11,L:9,C:10,V:100}]*30+[{H:11.2,L:10,C:10.8,V:200}]);g['Ngày']=pd.date_range('2025-01-01',periods=len(g))
render_views(st,{'D':dict(enough=True,dir=1,g=g),'W':dict(enough=True,dir=1),'M':dict(enough=True,dir=1)},{},dict(state='BASE_HL',entry=10.5,stop=9,close=10.8))
render_sector_context(st,'IDC','BĐS',[],date(2026,12,11))''').run()
        self.assertFalse(a.exception);self.assertTrue(any('TIỆM CẬN KHÁNG CỰ' in m.value for m in a.markdown));a.run();self.assertFalse(a.exception)
if __name__=='__main__':unittest.main()
