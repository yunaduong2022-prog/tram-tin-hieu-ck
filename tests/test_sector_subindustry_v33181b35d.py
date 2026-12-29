import copy,datetime as dt,unittest
import pandas as pd
import sector_subindustry_v33181b35a as A
import sector_subindustry_rules_v33181b35d as D
import sector_investment_v33181b29 as I

def raw(code, rule, board='HOSE', mapping='min_label'):
    parent,path=D.CONTEXTS[rule[0]]
    return dict(symbol=code,exchange=board,parent=parent,child='Chưa phân nhóm',mapping=mapping,icb=[list(p) for p in path])

class B35D(unittest.TestCase):
    def test_each_evidence_and_context(self):
        for code,rule in D.SOURCES.items():
            with self.subTest(code=code):
                r=raw(code,rule); before=copy.deepcopy(r); z=A.classify(r,A.REVIEW_DATE)
                self.assertEqual(z['state'],'SOURCE_RESEARCH');self.assertEqual(z['child'],rule[1]);self.assertEqual(z['source'],rule[2]);self.assertEqual(z['exposures'],rule[3]);self.assertEqual(z['parent'],r['parent']);self.assertEqual(z['canonical_child'],r['child']);self.assertEqual(r,before)
                for bad in (dict(r,exchange='UPCOM'),dict(r,icb=[]),dict(r,parent='Unknown'),dict(r,mapping='icb_conflict')):
                    self.assertNotEqual(A.classify(bad,A.REVIEW_DATE)['source'],rule[2])
                for days in (-1,91):
                    day=A.REVIEW_DATE+dt.timedelta(days=days);self.assertEqual(A.classify(r,day),A._classify_b35c(r,day))
    def test_flags_conflict_and_parent_unchanged(self):
        for code,rule in D.FLAGS.items():
            r=raw(code,rule,mapping='icb_conflict' if code=='VIF' else 'min_label');z=A.classify(r,A.REVIEW_DATE)
            self.assertEqual(z['parent'],r['parent']);self.assertEqual(z['parent_review_url'],rule[1]);self.assertTrue(z['parent_review'])
            if code=='VIF': self.assertEqual(z['state'],'EXCLUDED_ICB_CONFLICT');self.assertEqual(A.review_priority(z)[0],1)
    def test_catalog_and_queue(self):
        rows=[raw(c,r) for c,r in D.SOURCES.items()]+[raw(c,r,mapping='icb_conflict' if c=='VIF' else 'min_label') for c,r in D.FLAGS.items() if c not in D.SOURCES];doc={'observed_date':'2026-12-29','rows':rows};before=copy.deepcopy(doc);cat=A.catalog(doc,review_day=A.REVIEW_DATE)
        self.assertEqual(doc,before);self.assertEqual(len(cat['rows']),len(rows));self.assertEqual(sum(len(c) for g in cat['groups'].values() for c in g.values()),len(rows)-1)
        f=A.full_classification_export(cat);q=A.review_queue(cat);self.assertEqual(len(f),len(rows));self.assertEqual(set(q['Mã']),set(D.FLAGS));self.assertEqual(q.iloc[0]['Mã'],'VIF')
    def test_unknown_and_empty(self):
        r=raw('ZZQ',D.SOURCES['VCG']);self.assertEqual(A.classify(r,A.REVIEW_DATE),A._classify_b35c(r,A.REVIEW_DATE))
        c=A.catalog({'observed_date':'2026-12-29','rows':[]});self.assertTrue(A.review_queue(c).empty);self.assertTrue(A.full_classification_export(c).empty)
    def test_themes(self):
        rows=[raw(c,r) for c,r in D.SOURCES.items()];rows.append(raw('VIF',D.FLAGS['VIF'],mapping='icb_conflict'));doc={'observed_date':'2026-12-29','rows':rows}; t=I.themes(doc)
        self.assertIn('BĐS khu công nghiệp',t['PHR']['groups']);self.assertIn('Thủy điện',t['SMA']['groups']);self.assertIn('Nước sạch',t['DNP']['groups']);self.assertNotIn('VIF',t)
    def test_no_price_no_metric(self):
        r=A.group_metrics({'stocks':pd.DataFrame()},['SMA','UIC'],'Điện');self.assertTrue(pd.isna(r['% kỳ']));self.assertTrue(pd.isna(r['RS kỳ']))
