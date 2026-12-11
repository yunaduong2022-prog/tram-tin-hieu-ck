import ast, importlib.util, sys, unittest
from pathlib import Path
from datetime import date
from tempfile import TemporaryDirectory
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from stock_foundation_v310 import fmt_vn, rs_description, scenario, annual_cfo, cashflow_warning
from stock_research_dashboard_v3064 import render_thesis,render_sector_facts
from test_research_v3065 import Recorder

class Foundation(unittest.TestCase):
    def test_number_locale_and_missing(self):
        self.assertEqual(fmt_vn(-1234.5),'-1.234,50');self.assertEqual(fmt_vn(2.5,signed=True),'+2,50');self.assertEqual(fmt_vn(float('nan')),'—');self.assertEqual(fmt_vn(None),'—')
    def test_rs_baseline_and_ma_independent(self):
        self.assertEqual(rs_description(99.8,97.2),'Yếu hơn từ đầu vùng xem · RS trên MA20');self.assertEqual(rs_description(110,115),'Mạnh hơn từ đầu vùng xem · RS dưới MA20');self.assertEqual(rs_description(None,100),'Chưa đủ RS')
    def test_scenario_existing_only(self):
        self.assertEqual(scenario({'enough':False,'fc':{'lo':1,'hi':2}}),[])
        s=scenario({'enough':True,'fc':{'lo':26.9,'hi':26.7,'sl':26,'t1':28.3,'t2':29.1}});self.assertEqual(s,[('Vùng giá dự kiến','26,7–26,9'),('Mức vô hiệu','26,0'),('Mục tiêu 1','28,3'),('Mục tiêu 2','29,1')])
    def test_cashflow_unit_and_missing(self):
        row={'Đơn vị CFO':'tỷ đồng','Nguồn CFO 2023–2025':'BCTC','CFO 2023':0,'CFO 2025':-17}
        self.assertEqual(annual_cfo(row),[('2023',0),('2025',-17)]);self.assertEqual(annual_cfo(dict(row,**{'Đơn vị CFO':'VND'})),[]);self.assertIsNotNone(cashflow_warning({'cfo':-1,'profit':2}));self.assertIsNone(cashflow_warning({'cfo':-1,'profit':-2}))
    def test_no_empty_editorial_and_sector(self):
        st=Recorder();render_thesis(st,'KBC',{},ROOT/'data',date(2026,12,11),hide_empty=True);self.assertEqual(st.calls,[])
        with patch('stock_research_dashboard_v3064.sector_key',return_value='kcn'),patch('stock_research_dashboard_v3064.sector_rows',return_value=[]):render_sector_facts(st,'KBC',{},ROOT/'data',date(2026,12,11),hide_empty=True)
        self.assertEqual(st.calls,[])
    def test_summary_before_chart_and_no_score_change(self):
        s=(ROOT/'app.py').read_text();fn=next(x for x in ast.parse(s).body if isinstance(x,ast.FunctionDef) and x.name=='page_stock');body=ast.get_source_segment(s,fn)
        self.assertIn('foundation=True',body);self.assertLess(body.index('summary_slot = st.container()'),body.index('reset_stock_layers("min302_layers_eod"'));self.assertLess(body.index('with summary_slot:'),body.index('SC.responsive_figure'));self.assertEqual(body.count('E.backtest_stats(a["trades"], a["n"], include_short)'),1)
    @unittest.skipUnless(importlib.util.find_spec('pandas'),'requires pandas')
    def test_same_cutoff_and_gap(self):
        import pandas as pd
        from foreign_session_card import choose_snapshot,card_html,multi_horizon
        days=list(pd.bdate_range('2026-10-01',periods=22));daily=pd.DataFrame({'Mã':'VNINDEX','Ngày':days})
        flows=pd.DataFrame([dict(symbol='KBC',trading_date=d.strftime('%Y-%m-%d'),data_source='SSI_IBOARD_PUBLIC_FOREIGN',net_val=-1e9) for d in days[:-1]])
        with TemporaryDirectory() as t:
            cal=Path(t)/'missing';m10,m20,stale=choose_snapshot(flows,'KBC',days[-1],daily,calendar_path=cal)
            self.assertTrue(stale);self.assertEqual(m10['dates'][-1],days[-2]);self.assertEqual(m20['dates'][-10:],m10['dates']);self.assertEqual(multi_horizon(m10,m20)['values'],(-1e9,-10e9,-20e9));self.assertEqual(card_html(m10,historical=True).count('GIAO DỊCH KHỐI NGOẠI'),1)
            m10,m20,stale=choose_snapshot(flows.drop(index=15),'KBC',days[-1],daily,calendar_path=cal);self.assertIsNone(m10['totals']['net_val']);self.assertIsNone(m20['totals']['net_val']);self.assertEqual(m10['coverage'],9)
            m10,m20,stale=choose_snapshot(flows,'KBC',days[-2],daily,calendar_path=cal);self.assertFalse(stale);self.assertEqual(m10['day'],days[-2])
    @unittest.skipUnless(importlib.util.find_spec('streamlit'),'requires real Streamlit runtime')
    def test_streamlit_summary(self):
        from streamlit.testing.v1 import AppTest
        a=AppTest.from_string('''import streamlit as st
from stock_foundation_v310 import summary
summary(st,dict(verdict='CHỜ',score=8,kind='amber',text='Theo dõi'),dict(enough=True,fc=dict(lo=26.7,hi=26.9,sl=26,t1=28.3,t2=29.1)),{'D':dict(enough=True,dir=1),'W':dict(enough=True,dir=0)},'Ngày')''').run();self.assertFalse(a.exception);a.run();self.assertFalse(a.exception)
if __name__=='__main__':unittest.main()
