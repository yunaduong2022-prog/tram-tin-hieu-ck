import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
import pandas as pd
import stock_research_common_v3318f3e1c as C
import stock_research_presentation_v3318f3e1b as P
import phr_money_flow_v3318f2 as F
from test_stock_research_presentation_f3e1b import fixture,official
from stock_company_research_v312 import idc_profile
from test_phr_money_flow_f2 import fixture as flow_fixture,D,ASOF
from valuation_refinement_v3176 import render_html

class Fake:
    def __init__(self):self.messages=[];self.keys=[]
    def info(self,v):self.messages.append(v)
    def warning(self,v):self.messages.append(v)
    def radio(self,label,options,**kw):self.keys.append(kw['key']);return 'Phiên'
    def caption(self,v):self.messages.append(v)
    def html(self,v):self.messages.append(v)
    def columns(self,*a,**kw):return [self,self]
    def container(self,*a,**kw):return self
    def expander(self,*a,**kw):return self
    def __enter__(self):return self
    def __exit__(self,*a):pass
    def markdown(self,v):self.messages.append(v)
    def plotly_chart(self,fig,**kw):self.keys.append(kw['key'])

class TestCommon(unittest.TestCase):
    def test_trend_states(self):
        for note,expected in [('P < MA20(D) 35.31 và MA50(D) 35.04','Yếu'),('P > MA20(W) 33.98, P < MA50(W) 36.42','Trung tính'),('P > MA20(M) 35.34 và MA50(M) 34.11','Mạnh'),('P ≈ MA20(D) 34.00, P > MA50(D) 33.00','Trung tính'),('P < MA20(D) 35.31; MA50(D) chưa có dữ liệu','Chưa đủ MA')]:self.assertEqual(C.trend_state(note)[0],expected)
    def test_range(self):
        self.assertAlmostEqual(C.range_position(34,33.4,37.1),16.216216,places=6)
        for x in [(34,34,34),(35,36,37),(None,1,2),(float('nan'),1,2),(True,1,2)]:self.assertIsNone(C.range_position(*x));self.assertEqual(C.range_html(*x),'')
    def test_history_and_business(self):
        d,f=fixture();c=P.historical_context(f,'IDC',d,'2026-12-25')
        for dark in (True,False):
            h=P.history_html(c,dark);self.assertIn('min-e1c-range',h);self.assertIn('Yếu',h);self.assertIn('Không phát sinh điểm TA',h)
            b=P.business_html(idc_profile(official()),dark);self.assertIn('<details',b);self.assertIn('Chưa xác minh',b);self.assertIn('</details>',b)
    def test_risk_scope(self):
        self.assertEqual(C.risk_html('PHR'),'');self.assertEqual(C.risk_html('HPG'),'')
        for dark in (True,False):
            h=C.risk_html('IDC',dark);self.assertIn('Chi phí vốn',h);self.assertIn('Pháp lý',h);self.assertNotIn('duy nhất',h)
    @patch('stock_research_hose_v3318f3e2.eligible',return_value=False)
    def test_flow_scope(self,_):
        self.assertFalse(F.render(None,'IDC',None,None));self.assertFalse(F.render(None,'HPG',None,None,shared=True))
        st=Fake();self.assertTrue(F.render(st,'IDC',None,None,eod=False,shared=True));self.assertFalse(st.keys)
    def test_shared_flow_missing_latest(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=Path(tmp);daily=flow_fixture(r);daily['Mã']=daily['Mã'].replace('PHR','IDC');daily=daily[~(daily['Mã'].eq('IDC')&daily['Ngày'].eq(ASOF))]
            for kind in F.FILES:
                p=r/F.FILES[kind];df=pd.read_csv(p);df['symbol']='IDC';df=df[df['trading_date']!=ASOF];df.to_csv(p,index=False)
            m=F.model(daily,'IDC',ASOF,'Phiên',r);self.assertIsNone(m['totals']['foreign']);self.assertIsNone(m['avg']);self.assertIsNone(m['totals']['proprietary']);self.assertEqual(m['asof'],ASOF)
            st=Fake();self.assertTrue(F.render(st,'IDC',daily,ASOF,root=r,shared=True));self.assertIn('min_shared_f2_IDC_period',st.keys);self.assertIn('min_shared_f2_IDC_cumulative',st.keys);self.assertTrue(any('Không lùi kỳ ngầm' in x for x in st.messages));self.assertTrue(any(x.startswith('IDC ·') for x in st.messages))
            # Same source reader isolates ticker; PHR receives no IDC values.
            self.assertIsNone(F.model(daily,'PHR',ASOF,'Phiên',r)['totals']['foreign'])
    def test_valuation(self):
        rows=[{'symbol':'IDC','pe':6.63,'pb':2.16,'roe':.31,'roa':None,'market_cap':None}]
        h=render_html('IDC',3,{},[],'KCN','2026-12-01',rows,True);self.assertIn('Snapshot lưu trữ · 2026-12-01',h);self.assertIn('min-e1c-archive',h)
        h=render_html('XYZ',3,{},[],'KCN',None,[],True);self.assertNotIn('min-e1c-archive',h)
    def test_route(self):
        r=Path(__file__).resolve().parents[1];a=(r/'app.py').read_text(encoding='utf-8-sig');self.assertIn('eod=data_mode == MODE_EOD, shared=True',a)
        s=(r/'stock_onepage_v3060.py').read_text(encoding='utf-8-sig');self.assertIn('if vh and _layout_pilot:',s);self.assertIn('không thay thế kỳ R2 thiếu',s);self.assertIn('Nhận định rủi ro lưu trữ',s)

if __name__=='__main__':unittest.main()
