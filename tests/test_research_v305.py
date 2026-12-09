import sys,unittest,json,tempfile
from pathlib import Path
from datetime import date
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import research_data_v301 as R
import research_broker_v305 as B
D=date(2026,12,9)
class Test305(unittest.TestCase):
    def test_seed(self):
        expected={'VRE':[29600,33000,35600],'FPT':[55180,64400],'SSI':[24600,26800],'MBB':[28000],'HPG':[32700]}
        for code,v in expected.items():
            notes=R.research_notes(code,asof=D)
            self.assertTrue(notes['thesis'] and notes['risks'],code)
            self.assertEqual(sorted(t['target_vnd'] for t in notes['targets']),v)
            self.assertTrue(all(t['url'].startswith('https://') for t in notes['targets']))
    def test_vre(self):
        s=B.snapshot(R.research_notes('VRE',asof=D)['targets'],23550,str(D),D)
        self.assertEqual(s['median'],33000);self.assertAlmostEqual(s['gap'],(33000/23550-1)*100)
        self.assertEqual(s['rated_count'],3);self.assertEqual(s['buy_count'],3)
        self.assertEqual((s['min'],s['max']),(29600,35600))
    def test_single_not_consensus(self):
        s=B.snapshot(R.research_notes('MBB',asof=D)['targets'],20000,str(D),D)
        self.assertIsNone(s['median']);self.assertIsNone(s['gap']);self.assertEqual(len(s['rows']),1)
    def test_price_guard(self):
        t=R.research_notes('VRE',asof=D)['targets']
        for px,day in [(None,str(D)),(0,str(D)),(23550,'2026-12-01'),(23550,'2026-12-10'),(23550,None)]:
            s=B.snapshot(t,px,day,D);self.assertIsNone(s['gap']);self.assertTrue(all(x['gap'] is None for x in s['rows']))
        t=R.research_notes('SSI',asof=D)['targets'];s=B.snapshot(t,23550,'2026-12-03',D)
        self.assertIsNone(s['gap']);self.assertIsNone(next(x['gap'] for x in s['rows'] if x['broker']=='DSC'))
    def test_unrated_not_buy(self):
        s=B.snapshot(R.research_notes('SSI',asof=D)['targets'],None,None,D)
        self.assertEqual((s['buy_count'],s['rated_count'],len(s['rows'])),(1,1,2))
    def test_missing_future_and_duplicate(self):
        self.assertEqual(B.snapshot([],asof=D)['rows'],[])
        t=dict(broker='A',target_vnd=100,date='2026-12-01',rating='MUA')
        self.assertEqual(B.snapshot([t,dict(t,target_vnd=120)],asof=D)['rows'],[])
        s=B.snapshot([t,dict(t,target_vnd=200,date='2026-12-02'),dict(t,broker='B',date='2026-12-10'),dict(t,broker='C',date='2026-01-01')],asof=D)
        self.assertEqual([r['target_vnd'] for r in s['rows']],[200])
    def test_does_not_load_technical(self):
        s=(ROOT/'research_broker_v305.py').read_text();self.assertNotIn('import engine',s);self.assertNotIn('import pandas',s);self.assertNotIn('requests.',s)
    def test_method(self):
        t=R.research_notes('VRE',asof=D)['targets'];self.assertEqual(next(x['method'] for x in t if x['broker']=='Shinhan'),'NAV')
