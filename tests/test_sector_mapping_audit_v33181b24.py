import csv
import itertools
import json
import string
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sector_master_v33181b2 as M
import sector_mapping_audit_v33181b24 as A

class MappingAudit(unittest.TestCase):
    def fixture(self):
        codes=[''.join(x) for x in itertools.product(string.ascii_uppercase,repeat=3)][:1758]
        s=[dict(symbol=x,exchange=b,type='s') for x,b in zip(codes,['HOSE']*412+['HNX']*299+['UPCOM']*804)]
        k=[dict(r,type='stock') for r in s]
        v=k+[dict(symbol=x,exchange='DELISTED',type='stock') for x in codes[1515:]]
        i=[dict(code=x,icbLv1=dict(code='T' if n<1001 else 'Z',name='Technology' if n<1001 else 'Unknown fixture')) for n,x in enumerate(codes[:1515])]
        for x in codes[1513:1515]:i.append(dict(code=x,icbLv1=dict(code='B',name='Banks')))
        doc=M.validate(M.collect(s,v,i,'2026-12-27T01:00:00+07:00',k,allow_icb_conflicts=True))
        report=dict(catalog_diagnostic=M.catalog_check(s,v,k)[1],icb_diagnostic=M.icb_check(i,{r['symbol'] for r in doc['rows']})[1])
        return doc,report
    def test_scale_and_board_reconciliation(self):
        d,r=self.fixture();c=A.coverage(d['rows']);self.assertEqual(c['ALL']['total'],1515);self.assertEqual(c['ALL']['min_mapped'],1001);self.assertEqual(c['ALL']['unmapped_icb'],512);self.assertEqual(c['ALL']['icb_conflict'],2)
        self.assertEqual(c['HOSE']['total'],412)
        for k in ['total','icb_matched','min_mapped','child_mapped','unmapped_icb','icb_conflict','missing_icb']:
            self.assertEqual(c['ALL'][k],sum(c[b][k] for b in A.BOARDS))
    def test_files_and_no_auto_mapping(self):
        d,r=self.fixture()
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);summary=A.write_audit(p,d,r)
            def read(n):
                with (p/n).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
            for n,count in [('catalog_audit.csv',1515),('hose_audit.csv',412),('unmapped_symbols.csv',512),('icb_conflicts.csv',2),('vci_quarantine.csv',243),('missing_icb.csv',0)]:self.assertEqual(len(read(n)),count)
            self.assertEqual(len(json.loads(read('icb_conflicts.csv')[0]['conflict_paths'])),2)
            review=read('icb_mapping_review.csv');self.assertEqual(sum(int(x['total']) for x in review),512);self.assertTrue(all(not x['proposed_parent'] and x['review_status']=='NEEDS_REVIEW' for x in review));self.assertFalse(summary['published']);self.assertEqual(summary['mapping_changes_applied'],0)
            self.assertEqual(json.loads((p/'coverage.json').read_text(encoding='utf-8')),summary)
            self.assertRaisesRegex(ValueError,'ICB_CONFLICT_PUBLICATION_BLOCKED',M.publish,p/'production',d,True,True);self.assertFalse((p/'production').exists())
    def test_duplicate_rejected(self):
        d,_=self.fixture();self.assertRaises(ValueError,A.coverage,d['rows']+d['rows'][:1])
    def test_empty_board_is_missing_not_zero_percent(self):self.assertIsNone(A.coverage([])['HOSE']['min_mapping_pct'])
    def test_excel_formula_escaped(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'a.csv';A.write_csv(p,['name'],[{'name':'=1+1'}]);self.assertIn("'=1+1",p.read_text(encoding='utf-8-sig'))
    def test_probe_only_cli(self):
        with patch('sys.argv',['probe','--report','unused','--publish','--audit-dir','unused']):
            self.assertRaisesRegex(SystemExit,'probe-only',M.main)

if __name__=='__main__':unittest.main()
