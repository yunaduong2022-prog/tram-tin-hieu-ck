import unittest,sys,importlib.util
from pathlib import Path
from unittest.mock import patch
from contextlib import nullcontext
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from stock_trading_context_v3111 import caution_at_resistance, context_scenarios, render_context, short_note
from stock_navigation_v311 import render_views, horizon_views

class FakeSt:
    def __init__(self):self.log=[]
    def __getattr__(self,name):
        def call(*args,**kw):
            self.log.append((name,args))
            if name=='columns':return [nullcontext() for _ in range(args[0])]
            if name=='expander':return nullcontext()
        return call

class Context3112(unittest.TestCase):
    def setUp(self):
        # Screenshot regression: close slightly above current resistance, older breakout being tested.
        self.ctx=dict(status='retest',close=36.4,resistance=36.3,support=33.5,range_low=33.4,atr=1.,retest=35.4,near_resistance=False)
        self.frames={k:dict(enough=True,dir=1) for k in 'DWM'}
        self.plan=dict(state='BASE_HL',entry=36.3,stop=33.07,close=36.4,t1=42.77,t2=46.)
    def test_retest_near_next_resistance(self):
        self.assertTrue(caution_at_resistance(self.ctx));self.assertIn('không mua đuổi',short_note(self.ctx))
        v=horizon_views(self.frames,{},self.plan,price_ctx=self.ctx)['Ngắn hạn'];self.assertEqual(v[:2],('CÓ THỂ TRADING','amber'))
        pos,neg=context_scenarios(self.ctx);self.assertIn('36,30',pos[1]);self.assertIn('35,40',neg[1]);self.assertIn('33,50',neg[1]);self.assertIn('33,40',neg[1])
    def test_no_trade_card_even_active(self):
        for ctx in (self.ctx,None):
            st=FakeSt()
            with patch('stock_trading_context_v3111.from_daily',return_value=ctx):
                render_views(st,self.frames,{},self.plan)
            log=str(st.log)
            for forbidden in ('Kịch bản trading ngắn hạn','Mốc 2R','Mốc 3R','Mức vô hiệu','42,77','46,00','Giá kích hoạt tham chiếu'):
                self.assertNotIn(forbidden,log)
            if ctx:
                self.assertIn('Vị trí giá & hai kịch bản',log);self.assertTrue(any(n=='warning' for n,_ in st.log))
                self.assertEqual([args[0] for n,args in st.log if n=='expander'],['Phương pháp xác định vùng giá'])
            else:self.assertIn('chưa đủ dữ liệu Ngày',log)
    def test_all_context_states(self):
        for state in ('near_resistance','near_support','middle','breakout','above_unconfirmed','retest','extended','breakdown'):
            ctx=dict(self.ctx,status=state,close=32 if state=='breakdown' else 36.4)
            a,b=context_scenarios(ctx);self.assertTrue(a[0] and b[0]);self.assertNotEqual(a,b)
            st=FakeSt();render_context(st,ctx);self.assertNotIn('Mốc 2R',str(st.log))
            if state=='breakdown':self.assertIn('chưa xác định hỗ trợ thấp hơn',b[1])
    def test_stale_context_not_computed(self):
        st=FakeSt()
        with patch('stock_trading_context_v3111.from_daily') as p:
            render_views(st,self.frames,{},self.plan,fresh=False);p.assert_not_called()
        self.assertNotIn('36,30',str(st.log));self.assertIn('CHƯA ĐỦ DỮ LIỆU',str(st.log))
    @unittest.skipUnless(importlib.util.find_spec('streamlit'),'requires Streamlit')
    def test_streamlit_render(self):
        from streamlit.testing.v1 import AppTest
        a=AppTest.from_string('''import streamlit as st
import pandas as pd
from stock_trading_context_v3111 import H,L,C,V
from stock_navigation_v311 import render_views
g=pd.DataFrame([{H:11,L:9,C:10,V:100}]*30+[{H:11.2,L:10,C:10.8,V:200}]);g['Ngày']=pd.date_range('2025-01-01',periods=len(g))
render_views(st,{'D':dict(enough=True,dir=1,g=g),'W':dict(enough=True,dir=1),'M':dict(enough=True,dir=1)},{},dict(state='BASE_HL',entry=10.5,stop=9,close=10.8,t1=13.5,t2=15))''').run()
        self.assertFalse(a.exception);self.assertTrue(any('Không mua đuổi' in w.value for w in a.warning));self.assertFalse(any('Kịch bản trading ngắn hạn' in e.label for e in a.expander));a.run();self.assertFalse(a.exception)
if __name__=='__main__':unittest.main()
