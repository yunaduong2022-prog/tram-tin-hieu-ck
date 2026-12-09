import ast,sys,unittest,tempfile,json
from datetime import date
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from data_quality_v303 import failures
from financial_catalog_v303 import profile_record,coverage,export_catalog
class DataCenter303(unittest.TestCase):
    def test_classify_and_dedup(self):
        m={'failed':['AAA: TARGET_MISSING','AAA: EMPTY_STOCKINFO','BBB: PRICE_BASELINE_MISMATCH','oops','../x: TARGET_MISSING']}
        d=failures(m);self.assertEqual(set(d),{'AAA','BBB'});self.assertEqual(d['BBB']['reason'],'PRICE_BASELINE_MISMATCH');self.assertIn('EMPTY_STOCKINFO',d['AAA']['detail'])
    def test_actual_metadata(self):
        m=json.loads((ROOT/'data/eod_meta.json').read_text(encoding='utf-8-sig'))
        d=failures(m);self.assertTrue(set(d).issubset({x.split(':')[0].strip().upper() for x in m.get('failed',[]) if ':' in x}))
    def test_quarters_not_growth(self):
        r=profile_record('VRE',ROOT/'data',date(2026,12,8));self.assertEqual(len(r['reviewed_discrete_quarters_vnd']),6);self.assertTrue(r['financial_blocks'])
        self.assertEqual(profile_record('FPT',ROOT/'data',date(2026,12,8))['reviewed_discrete_quarters_vnd'],[])
    def test_coverage(self):
        r=coverage(['VRE','FPT','VNINDEX','VRE'],ROOT/'data',date(2026,12,8));self.assertEqual(len(r),2);self.assertEqual(r[1]['Quý đủ DT và LNST mẹ'],6)
    def test_empty(self):
        with tempfile.TemporaryDirectory() as d:
            r=profile_record('AAA',d);self.assertEqual(r['financial_blocks'],[]);self.assertEqual(r['reviewed_discrete_quarters_vnd'],[])
    def test_export(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(export_catalog(['VRE','VNINDEX'],d,ROOT/'data',date(2026,12,8)),1)
            self.assertEqual(json.loads((Path(d)/'VRE.json').read_text())['code'],'VRE')
    def test_one_bundle_route(self):
        s=(ROOT/'app.py').read_text();ast.parse(s);self.assertIn('SC.prepare_once(_build_eod_bundle_v303)',s);self.assertNotIn('SC.save({',s);self.assertIn('_PREPARED_KEY if _PREPARED_KEY else',s)
    def test_guarded_engine(self):
        s=(ROOT/'min_data_center_v303.py').read_text();self.assertIn('engine.add_indicators(engine.resample_ohlcv(base, tf))',s);self.assertIn('engine.mask_chg_gaps',s);self.assertIn('build_frames_low_memory',s)
if __name__=='__main__':unittest.main()
