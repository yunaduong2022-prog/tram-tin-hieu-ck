import copy, datetime as dt, json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import sector_master_v33181b2 as M
import sector_readiness_v33181b26 as R
import sector_universe_v33181 as U

class Readiness(unittest.TestCase):
    def setUp(self):
        self.day=dt.date(2026,12,27)
        self.rows=[dict(symbol=s,exchange=b,icb=[],parent=U.UNKNOWN,child=U.NO_CHILD,mapping='icb_conflict') for s,b in [('VIF','HNX'),('VNH','UPCOM')]]
        self.conflicts={s:[list(map(list,p)) for p in r['paths']] for s,r in R.REVIEWS.items()}
    def review(self,day=None):return R.conflict_review(self.rows,self.conflicts,day or self.day)
    def test_vif_supported_vnh_unresolved(self):
        a,b=self.review();self.assertEqual(a['proposed_parent'],'Gỗ & giấy');self.assertEqual(a['review_state'],'SUPPORTED_MIN_CANDIDATE');self.assertEqual(b['review_state'],'INSUFFICIENT_EVIDENCE');self.assertFalse(b['proposed_parent']);self.assertTrue(all(x['source_conflict_retained'] for x in (a,b)))
    def test_changed_path_does_not_match(self):
        self.conflicts['VIF'][0][-1][1]='9999';self.assertEqual(self.review()[0]['review_state'],'NEEDS_REVIEW')
    def test_changed_board_does_not_match(self):
        self.rows[0]['exchange']='HOSE';self.assertFalse(self.review()[0]['proposed_parent'])
    def test_extra_path_does_not_match(self):
        self.conflicts['VIF'].append([[1,'1','New']]);self.assertFalse(self.review()[0]['proposed_parent'])
    def test_date_window(self):
        for day in (self.day-dt.timedelta(days=1),self.day+dt.timedelta(days=31)):
            self.assertFalse(self.review(day)[0]['proposed_parent'])
    def test_conflict_mismatch(self):
        self.conflicts.pop('VNH');self.assertRaises(ValueError,self.review)
    def test_archive_dates_and_integrity(self):
        import itertools,string
        symbols={''.join(x) for x in list(itertools.product(string.ascii_uppercase,repeat=3))[:200]}
        with tempfile.TemporaryDirectory() as t:
            folder=Path(t)/'hose_public_v3310'/'catalog';folder.mkdir(parents=True)
            self.assertIsNone(R.hose_archive(t,self.day,symbols)[0]['matched_count'])
            payload=dict(schema=1,date='2026-12-26',market='HOSE',source='SSI iBoard công khai',complete=False,retrieved='2026-12-26T10:00:00+07:00',stocks={s:{'listed':None} for s in symbols})
            p=folder/'2026-12-26.json';p.write_text(json.dumps(payload));(folder/'2026-12-28.json').write_text('{}')
            a,details=R.hose_archive(t,self.day,symbols);self.assertEqual(a['matched_count'],200);self.assertTrue(a['exact_match']);self.assertFalse(a['official_listing_verified']);self.assertEqual(len(details),200)
            altered=(symbols-{next(iter(symbols))})|{'ZZZ'};a,_=R.hose_archive(t,self.day,altered);self.assertEqual((a['only_live_count'],a['only_archive_count']),(1,1));self.assertFalse(a['exact_match'])
            self.assertEqual(R.hose_archive(t,dt.date(2027,1,4),symbols)[0]['status'],'INVALID_ARCHIVE')
            self.assertEqual(R.hose_archive(t,dt.date(2027,1,6),symbols)[0]['status'],'NO_RECENT_ARCHIVE')
            payload['complete']=True;p.write_text(json.dumps(payload));self.assertEqual(R.hose_archive(t,self.day,symbols)[0]['status'],'INVALID_ARCHIVE')
    def test_readiness_not_mutating_or_publishable(self):
        d=dict(observed_date=self.day.isoformat(),observed_at='2026-12-27T02:11:25+07:00',rows=self.rows+[dict(symbol='AAA',exchange='HOSE',icb=[[1,'B','Banks']],parent='Ngân hàng',child=U.NO_CHILD,mapping='min_label')]);before=copy.deepcopy(d)
        with tempfile.TemporaryDirectory() as t:
            result=R.readiness(d,{'icb_diagnostic':{'active_conflicts':self.conflicts}},t,t)
            self.assertEqual(d,before);self.assertEqual(result['supported_min_candidates'],1);self.assertEqual(result['canonical_conflicts'],2);self.assertTrue(result['hose_mapping_complete']);self.assertTrue(result['publication_blocked_by_icb']);self.assertFalse(result['published']);self.assertEqual(result['official_listing_status'],'not_verified_marketwide');self.assertTrue((Path(t)/'conflict_resolution_review.csv').exists())
    def test_real_publish_gate_unchanged(self):
        with tempfile.TemporaryDirectory() as t, patch.object(M,'validate'):
            with self.assertRaisesRegex(ValueError,'ICB_CONFLICT_PUBLICATION_BLOCKED'): M.publish(t,{'icb_conflict_symbols':['VIF','VNH']},True,True)
            self.assertEqual(list(Path(t).iterdir()),[])
