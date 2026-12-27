import copy,datetime as dt,tempfile,unittest,urllib.error,io,json
from pathlib import Path
from unittest.mock import patch
import sector_subindustry_v33181b27 as B
import sector_public_http_v33181b2 as H
import sector_master_v33181b2 as M
from sector_universe_v33181 import NO_CHILD

class Subindustry(unittest.TestCase):
    def row(self,s='NT2'):
        p,path,*_=B.ISSUER_RULES[s]
        return dict(symbol=s,exchange='HOSE',parent=p,child=NO_CHILD,mapping='min_label',icb=path)
    def test_issuer(self):
        self.assertEqual(B.review(self.row(),B.REVIEW_DATE)['proposed_child'],'Nhiệt điện')
    def test_mixed(self):
        self.assertEqual(B.review(self.row('HPG'),B.REVIEW_DATE)['state'],'MULTI_BUSINESS_REVIEW')
    def test_expired_and_future(self):
        for offset in (-1,91): self.assertEqual(B.review(self.row(),B.REVIEW_DATE+dt.timedelta(days=offset))['state'],'ISSUER_REVIEW_EXPIRED')
    def test_guard(self):
        for field,value in [('exchange','HNX'),('parent','Other'),('icb',[(1,'X','Other')])]:
            r=self.row();r[field]=value;self.assertEqual(B.review(r,B.REVIEW_DATE)['state'],'ISSUER_CONTEXT_CHANGED')
    def test_conflict(self):
        r=self.row();r['mapping']='icb_conflict';self.assertEqual(B.review(r,B.REVIEW_DATE)['state'],'EXCLUDED_ICB_CONFLICT')
    def test_existing(self):
        r=self.row();r['child']='Original';self.assertEqual(B.review(r,B.REVIEW_DATE)['state'],'EXISTING_CANONICAL')
    def test_exact_path(self):
        path,(p,c)=next(iter(B._PATH_RULES.items()));r=dict(symbol='AAA',exchange='HOSE',parent=p,child=NO_CHILD,mapping='min_label',icb=path)
        self.assertEqual(B.review(r,B.REVIEW_DATE)['proposed_child'],c)
        r['icb']=path[1:];self.assertEqual(B.review(r,B.REVIEW_DATE)['state'],'NEEDS_REVIEW')
    def test_broad_not_guessed(self):
        r=self.row();r['symbol']='AAA';self.assertEqual(B.review(r,B.REVIEW_DATE)['state'],'NEEDS_REVIEW')
    def test_audit_no_mutation(self):
        d=dict(observed_date='2026-12-27',observed_at='2026-12-27T12:00:00+07:00',rows=[self.row(),self.row('HPG')]);before=copy.deepcopy(d)
        with tempfile.TemporaryDirectory() as t:
            result=B.subindustry_audit(d,t);self.assertEqual(d,before);self.assertEqual(result['coverage']['HOSE']['candidate_plus_existing'],1);self.assertTrue((Path(t)/'hose_subindustry_review.csv').is_file());self.assertFalse(result['published'])

class Transport(unittest.TestCase):
    def test_retry_503_and_success(self):
        q=H.Probe();seq=[('HTTP_ERROR',503,None),('JSON_RECEIVED',200,[{'x':1}])]
        def once(*args):
            status,code,body=seq.pop(0);q.events.append(dict(status=status,http_status=code));return body
        with patch.object(q,'_get_once',side_effect=once),patch.object(H.time,'sleep') as sleep:
            self.assertEqual(q.get('test',H.SSI),[{'x':1}]);sleep.assert_called_once_with(1);self.assertEqual([e['attempt'] for e in q.events],[1,2])
    def test_403_429_block(self):
        for code in (401,403,429):
            q=H.Probe();err=urllib.error.HTTPError(H.SSI,code,'blocked',{},io.BytesIO())
            with patch.object(q.opener,'open',side_effect=err) as op,patch.object(H.time,'sleep') as sleep:
                self.assertIsNone(q.get('test',H.SSI));self.assertIsNone(q.get('test',H.SSI));op.assert_called_once();sleep.assert_not_called()
    def test_empty_retries_bounded(self):
        q=H.Probe()
        def once(*args):q.events.append(dict(status='JSON_RECEIVED'));return []
        with patch.object(q,'_get_once',side_effect=once),patch.object(H.time,'sleep'):
            self.assertEqual(q.get('test',H.SSI),[]);self.assertEqual(len(q.events),3)
    def test_timeout_retries(self):
        q=H.Probe()
        with patch.object(q.opener,'open',side_effect=urllib.error.URLError(TimeoutError())),patch.object(H.time,'sleep'):
            self.assertIsNone(q.get('test',H.SSI));self.assertEqual(len(q.events),3);self.assertEqual(q.events[-1]['reason_type'],'TimeoutError')
    def test_schema_no_retry(self):
        q=H.Probe()
        def once(*args):q.events.append(dict(status='INVALID_JSON_OR_HTML'));return None
        with patch.object(q,'_get_once',side_effect=once),patch.object(H.time,'sleep') as sleep:
            self.assertIsNone(q.get('test',H.SSI));sleep.assert_not_called()
    def test_safe_diagnostics(self):
        self.assertEqual(M.source_status([dict(name='X',status='HTTP_ERROR',url='private',attempt=1,http_status=503)]),[dict(name='X',status='HTTP_ERROR',attempt=1,http_status=503)])
    def test_last_good_absence(self):
        with tempfile.TemporaryDirectory() as t:
            r=M.last_good_status(t,'2026-12-27T12:00:00+07:00');self.assertEqual(r['status'],'NO_APPROVED_SNAPSHOT');self.assertFalse(r['used_as_live'])
    def test_last_good_not_substituted(self):
        with patch.object(M,'latest',return_value=dict(observed_date='2026-12-26',rows=[])):
            r=M.last_good_status('data','2026-12-27T12:00:00+07:00');self.assertEqual(r['age_days'],1);self.assertFalse(r['used_as_live'])
