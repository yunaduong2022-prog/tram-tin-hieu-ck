import copy, datetime as dt, unittest
import pandas as pd
import sector_subindustry_v33181b35a as A
import sector_subindustry_rules_v33181b35c as R
import sector_preview_v33181b28 as P
import sector_investment_v33181b29 as I
from test_sector_subindustry_v33181b35 import row

class B35C(unittest.TestCase):
    def test_rules_and_partition(self):
        rows=[]
        for code, rule in {**R.SOURCES,**R.CANDIDATES}.items():
            i, child=rule[:2]; parent,path=R.CONTEXTS[i]; raw=row(code,path);rows.append(raw)
            z=A.classify(raw,A.REVIEW_DATE)
            self.assertEqual(z['child'],child,code)
            self.assertEqual(z['parent'],parent,code)
            self.assertEqual(z['canonical_child'],raw['child'],code)
            self.assertEqual(z['state'],'SOURCE_RESEARCH' if code in R.SOURCES else 'EDITORIAL_CANDIDATE',code)
            if code in R.CANDIDATES:self.assertFalse(z['exposures']);self.assertFalse(z['reviewed'])
            wrong=copy.deepcopy(raw);wrong['icb']=[]
            self.assertNotEqual(A.classify(wrong,A.REVIEW_DATE)['source'],z['source'])
            conflict=copy.deepcopy(raw);conflict['mapping']='icb_conflict'
            self.assertTrue(A.classify(conflict,A.REVIEW_DATE)['state'].startswith('EXCLUDED_'))
            outside=copy.deepcopy(raw);outside['exchange']='UPCOM'
            self.assertEqual(A.classify(outside,A.REVIEW_DATE),A._classify_b35b(outside,A.REVIEW_DATE))
            if code in R.SOURCES:
                for days in (-1,91):self.assertEqual(A.classify(raw,A.REVIEW_DATE+dt.timedelta(days=days)),A._classify_b35b(raw,A.REVIEW_DATE+dt.timedelta(days=days)))
        doc={'observed_date':'2026-12-29','rows':rows};old=copy.deepcopy(doc);cat=A.catalog(doc,review_day=A.REVIEW_DATE)
        for parent,codes in P.catalog(doc)['parents'].items():self.assertEqual(A.members(cat,parent,A.ALL),sorted(codes))
        self.assertEqual(doc,old)
        self.assertEqual(set(A.review_queue(cat)['Mã']),set(R.CANDIDATES))
    def test_themes(self):
        doc={'observed_date':'2026-12-29','rows':[row(c,R.CONTEXTS[v[0]][1]) for c,v in {**R.SOURCES,**R.CANDIDATES}.items()]}
        t=I.themes(doc)
        self.assertIn('BĐS khu công nghiệp',t['GVR']['groups']);self.assertIn('BĐS khu công nghiệp',t['KSB']['groups']);self.assertIn('HRC',t['HPG']['groups']);self.assertNotIn('TNC',t)
    def test_pending_and_missing(self):
        raw=row('SMA',R.CONTEXTS[R.SOURCES['C47'][0]][1]);self.assertEqual(A.classify(raw,A.REVIEW_DATE)['child'],A.PENDING)
        result={'stocks':pd.DataFrame({'% kỳ':[1.,None,None],'RS kỳ':[2.,None,None]},index=['A','B','C'])}
        self.assertTrue(pd.isna(A.group_metrics(result,['A','B','C'],'Test')['% kỳ']))
    def test_full_export(self):
        doc={'observed_date':'2026-12-29','rows':[row('CRV',R.CONTEXTS[R.SOURCES['CRV'][0]][1]),row('ZZQ',R.CONTEXTS[R.SOURCES['CRV'][0]][1])]}
        cat=A.catalog(doc,review_day=A.REVIEW_DATE); t=A.full_classification_export(cat)
        self.assertEqual(set(t['Mã']),{'CRV','ZZQ'});self.assertEqual(len(t),2)
