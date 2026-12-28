import unittest,tempfile,json
from pathlib import Path
from datetime import date
from decimal import Decimal
from unittest.mock import patch
from contextlib import nullcontext
import stock_research_hose_v3318f3e2 as H
import stock_research_layout_v3318f3e1a as L
import stock_research_common_v3318f3e1c as C
import stock_flat_navigation_v33162 as N
import financial_premium_v3318f1b as P
from test_stock_research_common_f3e1c import Fake
from test_phr_money_flow_f2 import fixture,ASOF
import phr_money_flow_v3318f2 as F
import pandas as pd

DAY=date(2026,12,27)
SYMBOLS=('HPG','FPT','MWG','KBC','DGC','VHM','HDG','MBB','SSI','BVH','PHR')
def snapshot(root,day='2026-12-26'):
    stocks={f'Z{i:02d}':{'name':'fixture'} for i in range(100)}
    stocks.update({f'Y{i:02d}':{'name':'fixture'} for i in range(100)})
    stocks.update({k:{'name':k} for k in SYMBOLS})
    obj=dict(schema=1,date=day,market='HOSE',source='SSI iBoard công khai',complete=False,stocks=stocks,retrieved=day+'T17:00:00+07:00')
    p=Path(root)/'data'/'hose_public_v3310'/'catalog'/(day+'.json');p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(obj,ensure_ascii=False),encoding='utf8');return obj,p

def rows():
    return [dict(period=f'2025-Q{q}',published=f'2025-{q*3+1:02d}-28' if q<4 else '2026-01-28',revenue_vnd=str(q*10**9),parent_profit_vnd=str(q*10**8),profit_vnd=str(q*2*10**8)) for q in range(1,5)]

def parsed_rows(code, parser=None):
    """Runtime fixture goes through the exact CSV source parser, not the raw string fixture."""
    import stock_financial_history_v3063 as history
    raw=[dict(ticker=code,year=r['period'][:4],quarter=r['period'][-1],
              period_kind='QUARTER',public_date=r['published'],isa3=r['revenue_vnd'],
              isa22=r['parent_profit_vnd'],isa20=r['profit_vnd']) for r in rows()]
    with patch.object(history.R,'rows',return_value=iter(raw)):
        return (parser or history.source_rows)(code,history.R.ROOT,'quarterly.csv',DAY)

class FinancialFake:
    def __init__(self,mode):self.mode=mode;self.htmls=[];self.fig={};self.captions=[];self.keys=[]
    def caption(self,s):self.captions.append(s)
    def radio(self,*a,**kw):self.keys.append(kw['key']);return self.mode
    def info(self,s):self.captions.append(s)
    def html(self,s):self.htmls.append(s)
    def markdown(self,*a):pass
    def container(self,**kw):return nullcontext()
    def plotly_chart(self,f,**kw):self.fig[kw['key']]=f

class TestHOSE(unittest.TestCase):
    def test_runtime_fixture_contract(self):
        from stock_research_dashboard_v3064 import annual_rows
        r=parsed_rows('PVS')
        self.assertEqual(len(r),4)
        for item in r:
            for k in ('revenue_vnd','parent_profit_vnd','profit_vnd'):
                self.assertIsInstance(item[k],float)
                self.assertEqual(item[k]/1e9,float(item[k])/1e9)
        self.assertEqual(annual_rows(r,DAY)[-1]['revenue_vnd'],10e9)
        self.assertEqual(H.archive_series(r,DAY),H.archive_series(rows(),DAY))
    def test_catalog_fail_closed(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertFalse(H.eligible('HPG',t,DAY));obj,p=snapshot(t)
            for s in SYMBOLS:self.assertTrue(H.eligible(s,t,DAY))
            for s in ('IDC','PVS','HUT','VNINDEX','HPG<script>'):self.assertFalse(H.eligible(s,t,DAY))
            self.assertFalse(H.eligible('HPG',t,date(2027,1,5)))
            snapshot(t,'2026-12-28');self.assertEqual(H.catalog(t,DAY)['date'],'2026-12-26')
            obj['market']='HNX';p.write_text(json.dumps(obj),encoding='utf8');self.assertIsNone(H.catalog(t,DAY))
    def test_layout_nav_risks(self):
        with tempfile.TemporaryDirectory() as t:
            snapshot(t);actual=H.catalog(t,DAY)
            real_eligible=H.eligible
            with patch.object(H,'catalog',return_value=actual), patch.object(H,'eligible',side_effect=lambda code,root=H.ROOT,asof=None:real_eligible(code,t,asof or DAY)):
                for s in SYMBOLS:
                    if s=='PHR':self.assertFalse(L.enabled(s));continue
                    self.assertTrue(L.enabled(s));self.assertTrue(C.enabled(s));self.assertEqual(N.section_items(s),list(L.NAV))
                self.assertTrue(L.enabled('IDC'));self.assertFalse(L.enabled('PVS'));self.assertEqual(N.section_items('PVS'),list(N.STANDARD));self.assertEqual(N.section_items('VNINDEX',{'VNINDEX'}),list(N.INDEX))
                h=C.risk_html('MBB',groups={'Ngân hàng':['MBB']});self.assertIn('Nợ xấu',h);self.assertNotIn('Nhu cầu thuê KCN',h)
                h=C.risk_html('HPG',groups={'Thép':['HPG']});self.assertIn('Nguyên liệu',h);self.assertNotIn('3.550',h)
    def test_transfer_layout_cutover(self):
        from listing_transfer_20261228 import CUTOVER
        with tempfile.TemporaryDirectory() as t:
            snapshot(t)
            real_eligible=H.eligible
            for day,expected in ((DAY,False),(date.fromisoformat(CUTOVER),True),(date(2027,1,12),False)):
                with patch.object(H,'eligible',side_effect=lambda code,root=H.ROOT,asof=None:real_eligible(code,t,asof or day)):
                    self.assertEqual(L.enabled('PVS'),expected)
                    self.assertEqual(C.enabled('PVS'),expected)
                    self.assertEqual(N.section_items('PVS'),list(L.NAV if expected else N.STANDARD))
                    self.assertFalse(L.enabled('ZZZ'))
                    self.assertFalse(L.enabled('VNINDEX'))
    def test_archive_missing_future_duplicate(self):
        r=rows();d,dates=H.archive_series(r,DAY);self.assertEqual(d['revenue'][(2025,1)],Decimal(1));self.assertEqual(P.aggregate(d,'Năm')[0]['revenue'][(2025,4)],Decimal(10))
        r[1]['parent_profit_vnd']=None;r[0]['revenue_vnd']='0';r.append(dict(r[2],revenue_vnd='999'));r.append(dict(period='2026-Q3',published='2027-01-01',revenue_vnd='123'))
        d,dates=H.archive_series(r,DAY);self.assertEqual(d['revenue'][(2025,1)],0);self.assertNotIn((2025,3),dates);self.assertNotIn((2026,3),dates);self.assertNotIn((2025,4),P.aggregate(d,'TTM')[0]['revenue'])
        self.assertNotIn((2025,4),P.aggregate(d,'Năm')[0]['parent_profit'])
    def test_archive_render(self):
        for mode in P.MODES:
            for dark in (True,False):
                st=FinancialFake(mode);self.assertTrue(H.render_archive(st,'HPG',rows(),DAY,dark));self.assertEqual(st.keys,['min_f3e2_archive_period_HPG']);self.assertEqual(len(st.fig['min_f3e2_archive_chart_HPG'].data),2);self.assertIn('Không phải bộ BCTC R2',st.captions[0]);self.assertNotIn('IDC',str(st.htmls))
        self.assertFalse(H.render_archive(FinancialFake('Quý'),'HPG',[],DAY))
    def test_flow_symbol_isolation(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);daily=fixture(root);daily=daily.assign(Mã=daily['Mã'].replace('PHR','HPG'))
            for kind in F.FILES:
                p=root/F.FILES[kind];df=pd.read_csv(p);df['symbol']='HPG';df.to_csv(p,index=False)
            with patch.object(H,'eligible',side_effect=lambda code,*a:code=='HPG'):
                st=Fake();self.assertTrue(F.render(st,'HPG',daily,ASOF,root=root,shared=True));self.assertIn('min_shared_f2_HPG_period',st.keys);self.assertIn('min_shared_f2_HPG_cumulative',st.keys)
                self.assertFalse(F.render(None,'PVS',None,None,shared=True));self.assertIsNone(F.model(daily,'PHR',ASOF,'Phiên',root)['totals']['foreign'])
if __name__=='__main__':unittest.main()
