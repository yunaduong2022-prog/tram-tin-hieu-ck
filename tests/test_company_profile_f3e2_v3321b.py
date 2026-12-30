import sys, unittest
from pathlib import Path
from datetime import date
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import company_profile_coverage_v3321b as B
DAY=date(2026,12,31)

class Coverage(unittest.TestCase):
    def test_missing_zero_and_stale(self):
        fields={'foreign_room_pct':{'value':0,'date':'2026-12-31'},'shares_outstanding':{'value':10,'date':'2026-01-01'},'website':{'value':'https://example.org'}}
        rows={r['field']:r for r in B.field_rows(fields,{},DAY)}
        self.assertEqual(rows['foreign_room_pct']['status'],'DATED_OBSERVATION')
        self.assertEqual(rows['shares_outstanding']['status'],'REVIEW_DUE')
        self.assertEqual(rows['website']['status'],'UNDATED_REFERENCE')
        self.assertEqual(rows['registered_shares']['status'],'MISSING')
        self.assertEqual(len(rows),14)
    def test_no_catalog(self):
        with patch.object(B.E,'catalog',return_value=None):
            with self.assertRaises(ValueError):B.inventory(ROOT/'data',DAY)
    def test_scope_and_candidate_not_promoted(self):
        cat={'date':'2026-12-30','complete':False,'stocks':{'AAA':{},'BBB':{},'CCC':{}}}
        evidence={'BBB':{'exchange':'HNX','security_type':'stock'},'CCC':{'exchange':'HOSE','security_type':'other'},'DDD':{'exchange':'HOSE','security_type':'stock','source':'TRANSFER'}}
        with patch.object(B.E,'catalog',return_value=cat),patch('security_master.evidence',return_value=evidence),patch.object(B.F,'references',return_value={'DDD':{'value':100,'as_of':'2026-12-30'}}),patch.object(B.F,'records',return_value=[]),patch.object(B.F,'fields',return_value={}),patch.object(B.F,'archive',return_value={}):
            r=B.inventory(ROOT/'data',DAY)
        self.assertEqual([x['symbol'] for x in r['detail']],['AAA','DDD'])
        self.assertEqual(r['coverage']['shares_outstanding']['MISSING'],2)
        q=next(x for x in r['queue'] if x['symbol']=='DDD' and x['field']=='shares_outstanding')
        self.assertEqual(q['local_candidate'],100);self.assertEqual(q['status'],'MISSING');self.assertEqual(r['production_writes'],0)
    def test_ui_source_integration(self):
        src=(ROOT/'company_profile_v3318f3e2d.py').read_text(encoding='utf8')
        self.assertEqual(src.count('render_coverage(st,F.fields(root,code,asof,items),snap,asof)'),1)
if __name__=='__main__':unittest.main()
