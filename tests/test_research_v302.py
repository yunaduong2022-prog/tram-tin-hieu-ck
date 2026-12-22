import ast, json, sys, tempfile, unittest
from datetime import date
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import research_data_v301 as R
import stock_workspace_v302 as W

class Research302(unittest.TestCase):
    def test_vre_quarters_exact(self):
        q=W.quarterly('VRE',asof=date(2026,12,8)); self.assertEqual(len(q),6)
        self.assertEqual(q[-1]['period'],'2026-Q3');self.assertEqual(q[-1]['revenue_vnd'],2373798000000);self.assertEqual(q[-1]['parent_profit_vnd'],1522067000000)
        self.assertEqual(sum(r['revenue_vnd'] for r in q if r['period'].startswith('2026')),7041287000000)
        self.assertEqual(sum(r['parent_profit_vnd'] for r in q if r['period'].startswith('2026')),4736855000000)
        self.assertNotIn('2025-Q4',[r['period'] for r in q])
    def test_vre_evidence(self):
        notes=R.research_notes('VRE',asof=date(2026,12,8));self.assertTrue(notes['profile']);self.assertEqual(len(notes['risks']),5);self.assertEqual(sum('BCTC hợp nhất' in x['source'] for x in notes['risks']),3);self.assertEqual(sorted(x['target_vnd'] for x in notes['targets']),[29600,33000,35600])
    def test_no_future_or_missing(self):
        self.assertEqual(W.quarterly('VRE',asof=date(2026,4,23)),[])
        self.assertEqual(W.quarterly('FPT'),[])
    def test_quality(self):
        q=W.quality('VRE');self.assertAlmostEqual(q['cfo'],-1330.812);self.assertGreater(q['profit'],0)
    def test_history_sparse(self):
        self.assertFalse(W.meaningful_history(R.history('VRE'),'P/E'));self.assertFalse(W.meaningful_history([{'P/E':2}]*8,'P/E'));self.assertTrue(W.meaningful_history([{'P/E':n} for n in (2,2,3,4)],'P/E'))
    def test_format(self):
        self.assertEqual(W.fmt(1234.5),'1.234,50');self.assertEqual(W.fmt(None),'—')
    def test_state(self):
        d={'min302_tf':'W','min302_layers_eod':['Dual Ichimoku'],'rng_D_8':'6M','large':object()};o=d.copy();W.preserve_state(d);self.assertEqual(d,o)
    def test_bds_valuation_guard(self):
        basis={'CP tham chiếu ZIP':'2272318410','Kỳ BCTC':'Q3/2026','Chênh lệch CP (%)':'-2.426'}
        state={'day':'2026-12-08','valuations':{'VRE':dict(price=23100,pe=23100/3254.6899974286616,pb=23100/22370.43003141448,eps=3254.6899974286616,bvps=22370.43003141448,basis=basis)},'results':{'VRE':{'score':88.6}}}
        m,n=W.valuation('VRE',{'P/E':'7.8'},23100,'2026-12-08',bds_state=state,ck_state={});self.assertEqual(m['P/E'],'7,10');self.assertEqual(m['P/B'],'1,03');self.assertEqual(m['Vốn hóa'],'52.491 tỷ');self.assertIn('Cảnh báo',n)
        for px,day in [(23000,'2026-12-08'),(23100,'2026-12-07'),(None,None)]:
            m,n=W.valuation('VRE',{'P/E':'7.8'},px,day,bds_state=state,ck_state={});self.assertEqual(m['P/E'],'7.8');self.assertIn('tham chiếu',n)
    def test_ck_valuation(self):
        raw={'CP lưu hành Q3 nguồn':'100000000','ROE TTM (%)':'12','EPS TTM tham chiếu (đ)':'2000','BVPS tham chiếu (đ)':'10000'}
        s={'day':'2026-12-08','prices':{'SSI':(2,10,20000)},'results':{'SSI':{'score':80,'raw':raw}}};m,n=W.valuation('SSI',{},20000,'2026-12-08',bds_state={},ck_state=s);self.assertEqual(m['P/E'],'10,00');self.assertEqual(m['Vốn hóa'],'2.000 tỷ')
    def test_quarters_reject_unreviewed_and_conflict(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)/'stock_research';d.mkdir();f=d/'AAA_quarters.json'
            r={'period':'2025-Q1','published':'2025-04-30','source':'Test fixture','url':'https://example.com/a','reviewed':True,'revenue_vnd':100,'parent_profit_vnd':0}
            doc={'symbol':'AAA','unit':'VND','scope':'consolidated','frequency':'discrete_quarter','rows':[r,dict(r,revenue_vnd=101),dict(r,period='2025-Q2',published='2025-07-30',reviewed=False),dict(r,period='2025-Q3',published='2025-01-01')]}
            f.write_text(json.dumps(doc));self.assertEqual(W.quarterly('AAA',tmp,date(2026,12,8)),[])
            doc['rows'].append(dict(r,published='2025-05-01',revenue_vnd=102));f.write_text(json.dumps(doc));v=W.quarterly('AAA',tmp,date(2026,12,8));self.assertEqual(v[0]['revenue_vnd'],102);self.assertEqual(v[0]['parent_profit_vnd'],0)
            doc['unit']='million VND';f.write_text(json.dumps(doc));self.assertRaises(ValueError,W.quarterly,'AAA',tmp)
    def test_routing_and_chart_features(self):
        src=(ROOT/'app.py').read_text();tree=ast.parse(src);f=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='page_stock');s=ast.get_source_segment(src,f)
        for name in ['make_chart','render_layer_controls','backtest_card','rsi_card','wyckoff_card','zones_card','signals_card','mtf_card','forecast_card','setup_card','DT.inject','CH.inject','_ma_row_html','foreign_session_card','dnse_online_private','_render_vip_scores_chart']:
            self.assertIn(name,s)
        self.assertNotIn('st.radio("Không gian phân tích"',s);self.assertGreater(s.rindex('_company_profile_below_chart()'),s.index('tf = c2.selectbox'));self.assertIn('mode="stock_compact"',s);self.assertIn('min302_technical_detail',s)
    def test_actual_read_all_pilot(self):
        for code in ('VRE','HPG','FPT','MBB','SSI','MWG','VHM','KBC','GAS','GMD'):
            W.quarterly(code);W.quality(code);R.financial_blocks(code);R.history(code)

if __name__=='__main__':unittest.main()
