import copy, datetime as dt, unittest
import pandas as pd
import sector_subindustry_v33181b35 as B
import sector_preview_v33181b28 as P
import sector_master_v33181b2 as M
import sector_investment_v33181b29 as I
from test_sector_preview_v33181b28 import fixture

def row(code,path,board='HOSE'):
    p,c,s=M.mapping(path)
    return dict(symbol=code,exchange=board,parent=p,child=c,mapping=s,icb=[list(x) for x in path])

class B35(unittest.TestCase):
    def doc(self):
        d=fixture();d['observed_date']='2026-12-29';d['rows'] += [row('HNA',B.ELECTRIC),row('GEG',B.ELECTRIC),row('POW',B.ELECTRIC),row('HND',B.ELECTRIC,'UPCOM'),row('VHM',B.PROPERTY),row('IDC',B.PROPERTY),row('HPG',B.ISSUER_RULES['HPG'][1])];return d
    def test_partition_and_no_mutation(self):
        d=self.doc();old=copy.deepcopy(d);before=P.catalog(d);c=B.catalog(d)
        for p,syms in before['parents'].items():
            self.assertEqual(B.members(c,p,B.ALL),sorted(syms))
            flat=[s for g in c['groups'][p].values() for s in g];self.assertEqual(len(flat),len(set(flat)))
        self.assertEqual(d,old);self.assertEqual(P.catalog(d),before)
    def test_conflict_excluded(self):
        c=B.catalog(self.doc());self.assertTrue(c['rows']['ZZZ']['state'].startswith('EXCLUDED'));self.assertNotIn('ZZZ',[s for p in c['groups'] for s in B.members(c,p,B.ALL)])
    def test_multi(self):
        c=B.catalog(self.doc());self.assertEqual(c['rows']['GEG']['child'],'Điện đa nguồn');self.assertEqual(c['rows']['HPG']['child'],B.PENDING);self.assertIn('Điện gió',c['rows']['GEG']['exposures']);self.assertIn('Điện mặt trời',I.themes(self.doc())['GEG']['groups'])
    def test_context_and_board(self):
        d=self.doc();c=B.catalog(d);self.assertNotIn('HND',c['rows']);self.assertEqual(B.catalog(d,'UPCOM')['rows']['HND']['child'],'Nhiệt điện than');x=row('HNA',B.MATERIALS);self.assertEqual(B.classify(x,B.REVIEW_DATE)['child'],B.PENDING)
    def test_source_expiry_and_future(self):
        x=row('HNA',B.ELECTRIC)
        for days in (-1,91):self.assertEqual(B.classify(x,B.REVIEW_DATE+dt.timedelta(days=days))['child'],B.PENDING)
    def test_legacy_guard(self):
        x=row('VHM',B.PROPERTY);r=B.classify(x,B.REVIEW_DATE);self.assertEqual(r['state'],'LEGACY_CANDIDATE');self.assertEqual(r['child'],'BĐS dân cư');x['icb']=[];self.assertEqual(B.classify(x,B.REVIEW_DATE)['child'],B.PENDING)
    def test_exact_tech_path(self):
        path=next(p for p,v in B._PATH_RULES.items() if v[1]=='Phần mềm');x=row('ABC',path);r=B.classify(x,B.REVIEW_DATE);self.assertEqual(r['child'],'Phần mềm');self.assertNotEqual(r['canonical_child'],'Phần mềm');self.assertEqual(r['state'],'ICB_RESEARCH')
    def test_no_guess(self):
        x=row('XYZ',B.ELECTRIC);self.assertEqual(B.classify(x,B.REVIEW_DATE)['child'],B.PENDING)
    def test_group_metrics_guard(self):
        c=B.catalog(self.doc());r={'stocks':pd.DataFrame({'% kỳ':[0.,2.],'RS kỳ':[1.,3.]},index=['GEG','POW'])};t=B.groups_table(r,c,'Điện').set_index('Nhóm con MIN');self.assertEqual(t.loc['Điện đa nguồn','% kỳ'],1.);self.assertTrue(pd.isna(t.loc['Thủy điện','% kỳ']));self.assertNotIn('Điểm ngành',t.columns)
    def test_no_price_retained(self):
        c=B.catalog(self.doc());t=B.groups_table({'stocks':pd.DataFrame()},c,'Điện');self.assertTrue(t['% kỳ'].isna().all());self.assertEqual(t['Số mã'].sum(),3)
    def test_new_source_date_separate(self):
        d=self.doc();d['observed_date']='2026-12-28';self.assertEqual(B.catalog(d)['rows']['HNA']['child'],B.PENDING);self.assertEqual(B.catalog(d,review_day=B.REVIEW_DATE)['rows']['HNA']['child'],'Thủy điện')
