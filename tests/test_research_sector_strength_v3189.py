import unittest,ast
from pathlib import Path
from stock_sector_strength_v3189 import select_rows,scope_for,render_html,fmt,PERIODS
ROOT=Path(__file__).resolve().parents[1]
class Strength(unittest.TestCase):
    def sample(self,p):
        return [{'Mã':c,f'RS {p}':v,'FA':'78 A','RS20':1.04} for c,v in [('HRC',7),('DRI',6),('GVR',5),('TRC',4),('DPR',3),('PHR',2),('ABC',None)]]
    def test_selection_preserves_shared_order(self):
        for p in PERIODS:
            rows,cur,n=select_rows(self.sample(p),'PHR',p,5)
            self.assertEqual([r['Mã'] for r in rows],['HRC','DRI','GVR','TRC','DPR','PHR']);self.assertEqual(cur['rank'],6);self.assertEqual(n,6)
            rows,cur,n=select_rows(self.sample(p),'ABC',p,5);self.assertIsNone(cur['rank']);self.assertEqual(rows[-1]['Mã'],'ABC')
            rows,cur,n=select_rows(self.sample(p),'PHR',p,None);self.assertEqual(len(rows),7)
    def test_missing_vs_zero(self):
        rows,cur,n=select_rows([{'Mã':'PHR','RS 20':0},{'Mã':'DRI','RS 20':float('nan')}],'PHR',20,5)
        self.assertEqual(n,1);self.assertEqual(cur['rank'],1);self.assertEqual(fmt(0),'0,00');self.assertEqual(fmt(None),'—')
        with self.assertRaises(ValueError):select_rows([{'Mã':'PHR'},{'Mã':'PHR'}],'PHR',20,5)
    def test_scope_and_theme(self):
        self.assertEqual(scope_for('PHR',{'Cao su':['PHR'],'Thép':['HPG']}),['Cao su'])
        rows,cur,n=select_rows(self.sample(20),'PHR',20,5)
        for dark in (True,False):
            h=render_html(rows,cur,n,8,'PHR','Cao su',20,'2026-12-18',dark,'VN-Index',openable=['DRI'])
            self.assertEqual(h.count('class="vme"'),1);self.assertIn('min3155_code=DRI',h);self.assertIn('6/6',h);self.assertIn('6/8',h);self.assertIn('Vol/MA20',h);self.assertIn('RS60',h);self.assertIn('đpt',h)
            self.assertIn('#e6eef6' if dark else '#182c42',h)
    def test_runtime_wiring(self):
        if not (ROOT/'app.py').exists():self.skipTest('standalone helper fixture')
        src=(ROOT/'app.py').read_text(encoding='utf-8-sig');page=next(x for x in ast.parse(src).body if isinstance(x,ast.FunctionDef) and x.name=='page_stock')
        for target in ('_render_company','_render_phr_unified'):
            calls=[x for x in ast.walk(page) if isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and x.func.id==target];self.assertEqual(len(calls),1);self.assertTrue(any(k.arg=='sector_strength' for k in calls[0].keywords))
        for file,anchor in [('stock_onepage_v3060.py',"heading('flow','Dòng tiền')"),('stock_research_unified_v3172.py',"anchor(st,'flow')")]:
            s=(ROOT/file).read_text(encoding='utf-8-sig');self.assertEqual(s.count('if sector_strength is not None:sector_strength()'),1);self.assertLess(s.index('if sector_strength is not None:sector_strength()'),s.index(anchor))
        s=(ROOT/'stock_sector_strength_v3189.py').read_text(encoding='utf8');self.assertIn('sector_engine.analytics(',s);self.assertIn('sector_engine.stock_table(',s)
    def test_shared_sector_table_contract(self):
        try:import pandas as pd
        except ImportError:self.skipTest('pandas not installed in no-site suite; dedicated CI runs with pandas')
        if not (ROOT/'min_sector_v3160.py').exists():self.skipTest('standalone helper fixture')
        import min_sector_v3160 as C
        dates=pd.bdate_range('2026-09-01',periods=66); day=dates[-1]
        raw=pd.DataFrame([{'Mã':c,'Ngày':d,'Giá đóng cửa':10+i*rate,'Khối lượng khớp lệnh':1000+i} for c,rate in [('PHR',.1),('DRI',.15),('HPG',.2)] for i,d in enumerate(dates)])
        mkt=pd.Series([100+i*.3 for i in range(len(dates))],index=dates); groups={'Cao su':['PHR','DRI'],'Thép':['HPG']};sc=pd.DataFrame([{'Mã':'PHR','Score':5},{'Mã':'DRI','Score':2},{'Mã':'HPG','Score':3}])
        _,stock,actual=C.analytics(raw,mkt,groups,day);self.assertEqual(actual,day)
        for p in PERIODS:
            table=C.stock_table(stock,groups['Cao su'],{'PHR':1000,'DRI':2000},sc,0,p)
            rows,cur,n=select_rows(table.to_dict('records'),'PHR',p,5)
            self.assertEqual([r['Mã'] for r in rows],table['Mã'].tolist());self.assertEqual(n,2);self.assertNotIn('HPG',[r['Mã'] for r in rows])
if __name__=='__main__':unittest.main()
