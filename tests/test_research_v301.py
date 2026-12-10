import unittest
from pathlib import Path
import tempfile, csv, json, sys, ast
from datetime import date
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import research_data_v301 as R

class TestResearch(unittest.TestCase):
    def test_symbol_and_missing(self):
        for x in ('../VRE','VRE/HPG',''):
            with self.assertRaises(ValueError): R.symbol(x)
        for x in ('nan','inf','',None,'—'):
            self.assertIsNone(R.number(x))
        self.assertEqual(R.number('0'),0)
    def test_actual_vre(self):
        p=R.profile('VRE',ROOT/'data')
        self.assertIn('Vincom Retail',p['name'])
        blocks=R.financial_blocks('VRE',ROOT/'data')
        b=next(b for b in blocks if b['file']=='bds_fa_inputs.csv')
        self.assertTrue(b['period']); self.assertIn('ROE TTM (%)',b['values'])
        self.assertNotIn('DTT quý (đơn vị nguồn)',b['values'])
        self.assertNotEqual(b['source'],'')
    def test_no_false_peers(self):
        g={'Bất động sản':['VRE','VHM','KDH'],'Họ Vingroup':['VRE','VHM']}
        self.assertEqual(R.peer_group('VRE',g)[1],('VRE',))
        self.assertEqual(R.peers('VRE',g,ROOT/'data')[2],[])
    def test_actual_history(self):
        h=R.history('VRE',ROOT/'data')
        self.assertTrue(h); self.assertEqual(len({x['date'] for x in h}),len(h))
        self.assertTrue(all(x['date'] for x in h))
    def test_real_coverage(self):
        for code in ('VRE','HPG','FPT','MBB','SSI','MWG','VHM','KBC','GAS','GMD'):
            p=R.profile(code,ROOT/'data'); self.assertEqual(p['code'],code)
            self.assertNotEqual(p['name'],code)
            R.financial_blocks(code,ROOT/'data'); R.quarterly_growth(code,ROOT/'data')
            R.history(code,ROOT/'data'); R.drivers(code,{},ROOT/'data')
    def test_quarters_missing_and_aggregate(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'lnst_quy.csv'; p.write_text('Mã,Tổng hợp,Q1/26,Q4/25,Q3/25\nAAA,0,0,,12\nBBB,1,45,12,10\n',encoding='utf-8')
            self.assertEqual(R.quarterly_growth('AAA',tmp),[{'period':'Q3/25','growth':12.0},{'period':'Q4/25','growth':None},{'period':'Q1/26','growth':0.0}])
            self.assertEqual(R.quarterly_growth('BBB',tmp),[])
    def test_missing_not_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(R.financial_blocks('ABC',tmp),[])
            self.assertEqual(R.history('ABC',tmp),[])
            self.assertEqual(R.consensus([])['median'],None)
            self.assertEqual(R.research_notes('ABC',tmp)['targets'],[])
    def test_duplicate_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'test.csv'; p.write_text('Mã,P/E\nABC,2\nABC,3\n',encoding='utf-8')
            self.assertEqual(R.row_for(tmp,'test.csv','ABC'),{})
    def test_reviewed_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)/'stock_research';d.mkdir()
            item=dict(text='Test',source='Synthetic test',url='https://example.com/report',date='2026-11-01',reviewed=True)
            (d/'ABC.json').write_text(json.dumps({'symbol':'ABC','thesis':[item,dict(item,reviewed=False),dict(item,date='2027-01-01'),dict(item,url='javascript:alert(1)')]}))
            self.assertEqual(len(R.research_notes('ABC',tmp,date(2026,12,8))['thesis']),1)
    def test_consensus(self):
        def t(b,p,d):return dict(broker=b,target_vnd=p,date=d)
        c=R.consensus([t('A',100,'2026-10-01'),t('a',120,'2026-11-01'),t('B',140,'2026-11-02'),t('C',900,'2025-11-01')],100,date(2026,12,8))
        self.assertEqual(c['median'],130);self.assertAlmostEqual(c['upside'],30);self.assertEqual(len(c['rows']),2)
        self.assertIsNone(R.consensus([t('A',100,'2026-11-01'),t('a',120,'2026-11-01')],100,date(2026,12,8))['median'])
    def test_integrated_chart_dispatch(self):
        src=(ROOT/'app.py').read_text(encoding='utf-8')
        ast.parse(src); self.assertEqual(src.count('MIN_RESEARCH_V301:'),0)
        self.assertIn('V3.0.2.2 · RAM sau chuẩn bị dữ liệu',src)
        self.assertIn('if main == "Cổ phiếu" and sub == "Biểu đồ":\n        return page_stock()',src)
        self.assertIn('_company_profile_below_chart()',src)
        self.assertIn('if main == "Livestream":\n        return page_livestream()',src)
    def test_peer_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'fundamentals_history.csv';p.write_text('Ngày chụp,Mã,P/E,P/B\n2026-11-01,AAA,2,1\n2026-10-01,BBB,3,1\n2026-11-01,CCC,4,2\n',encoding='utf-8')
            _,stamp,ps=R.peers('AAA',{'Ngành':['AAA','BBB','CCC']},tmp)
            self.assertEqual(stamp,'2026-11-01');self.assertEqual([p['Mã'] for p in ps],['AAA','CCC'])

if __name__=='__main__':unittest.main()
