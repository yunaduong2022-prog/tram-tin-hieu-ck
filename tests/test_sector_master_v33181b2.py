import copy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import sector_master_v33181b2 as M
import sector_universe_v33181 as U
import sector_public_http_v33181b2 as H

class Master(unittest.TestCase):
    def setUp(self):
        self.p=patch.multiple(M,MIN_REFERENCE=3,MIN_ICB_COVERAGE=.65);self.p.start();self.addCleanup(self.p.stop)
        self.stamp='2026-12-26T23:50:00+07:00'; self.s=[dict(symbol='FPT',exchange='HOSE',type='s'),dict(symbol='VGI',exchange='UPCOM',type='s'),dict(symbol='CMG',exchange='HNX',type='s'),dict(symbol='E1VFVN30',exchange='HOSE',type='etf')]
        self.v=[dict(symbol=r['symbol'],exchange=r['exchange'],type='stock') for r in self.s[:3]]
        self.i=[dict(code='FPT',icbLv1=dict(code='T',name='Technology'),icbLv2=dict(code='SW',name='Software and Computer Services')),dict(code='VGI',icbLv1=dict(code='TEL',name='Telecommunications'),icbLv2=dict(code='M',name='Mobile Telecommunications')),dict(code='CMG',icbLv1=dict(code='T',name='Technology'))]
    def doc(self):return M.collect(self.s,self.v,self.i,self.stamp)
    def test_three_boards_and_etf(self):
        d=M.validate(self.doc());self.assertEqual(len(d['rows']),3);self.assertEqual(M.summary(d)['boards'],{'HOSE':1,'HNX':1,'UPCOM':1})
    def test_parent_union_and_child(self):
        d=self.doc();self.assertEqual({r['parent'] for r in d['rows']},{'Công nghệ – Viễn thông'});self.assertEqual(M.summary(d)['child_mapped'],2)
    def test_unmapped_not_guessed(self):
        self.i[0]=dict(code='FPT',icbLv1=dict(code='X',name='Unexpected label'));r=next(r for r in self.doc()['rows'] if r['symbol']=='FPT');self.assertEqual(r['parent'],U.UNMAPPED)
    def test_missing_icb_retained(self):
        self.i.pop();d=self.doc();self.assertEqual(M.summary(d)['missing_icb'],['CMG']);self.assertEqual(len(d['rows']),3)
    def test_mismatching_board(self):
        self.v[2]['exchange']='HOSE';self.assertRaisesRegex(ValueError,'CONFLICT',self.doc)
    def test_mismatching_set(self):
        self.v.pop();self.assertRaisesRegex(ValueError,'CONFLICT',self.doc)
    def test_duplicate_conflict(self):
        self.i.append(dict(code='FPT',icbLv1=dict(code='N',name='Banks')));self.assertRaisesRegex(ValueError,'ICB_CONFLICT',self.doc)
    def test_empty_source(self):
        self.s=[];self.assertRaises(ValueError,self.doc)
    def test_low_coverage(self):
        self.i=[];self.assertRaisesRegex(ValueError,'COVERAGE',self.doc)
    def test_explicit_rights(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertRaisesRegex(ValueError,'NOT_APPROVED',M.publish,t,self.doc());self.assertFalse(list(Path(t).iterdir()))
    def test_history_and_transition(self):
        with tempfile.TemporaryDirectory() as t:
            d=self.doc();M.publish(t,d,True);self.assertIsNone(M.latest(t,'2026-12-25'));self.assertIsNone(M.publish(t,d,True));self.stamp='2026-12-28T17:30:00+07:00';self.s[2]['exchange']=self.v[2]['exchange']='HOSE';n=self.doc();M.publish(t,n,True);self.assertEqual(M.summary(n,d)['board_changes'],1);self.assertEqual(M.latest(t,'2026-12-26')['rows'],d['rows']);self.assertEqual(M.latest(t,'2026-12-28')['rows'],n['rows'])
    def test_same_day_no_overwrite(self):
        with tempfile.TemporaryDirectory() as t:
            d=self.doc();p=M.publish(t,d,True);original=p.read_bytes();self.s[2]['exchange']=self.v[2]['exchange']='HOSE';self.assertRaisesRegex(ValueError,'NO_OVERWRITE',M.publish,t,self.doc(),True);self.assertEqual(p.read_bytes(),original)
    def test_shrink(self):
        with tempfile.TemporaryDirectory() as t:
            M.publish(t,self.doc(),True);self.stamp='2026-12-28T17:30:00+07:00';self.s[2]['symbol']=self.v[2]['symbol']='AAA';self.i[2]['code']='AAA';self.assertRaisesRegex(ValueError,'SHRINK',M.publish,t,self.doc(),True)
    def test_no_false_listing_status(self):self.assertEqual({r['listing_status'] for r in self.doc()['rows']},{'unknown'})
    def test_tampered_mapping_rejected(self):
        d=self.doc();d['rows'][0]['parent']='Thép';self.assertRaisesRegex(ValueError,'mapping',M.validate,d)
    def test_tampered_date_rejected(self):
        d=self.doc();d['observed_date']='2026-12-25';self.assertRaisesRegex(ValueError,'date',M.validate,d)
    def test_duplicate_code_rejected(self):
        d=self.doc();d['rows'].append(copy.deepcopy(d['rows'][0]));self.assertRaisesRegex(ValueError,'row',M.validate,d)
    def test_no_future_snapshot(self):
        with tempfile.TemporaryDirectory() as t:
            self.stamp='2026-12-28T17:30:00+07:00';M.publish(t,self.doc(),True);self.assertIsNone(M.latest(t,'2026-12-27'))

class Quarantine(unittest.TestCase):
    setUp=Master.setUp
    def kbs(self):return copy.deepcopy(self.v[:3])
    def extra(self,**kwargs):self.v.append(dict(symbol='ZZZ',exchange='UNVERIFIED',type='stock',**kwargs))
    def qdoc(self,k=None):return M.collect(self.s,self.v,self.i,self.stamp,self.kbs() if k is None else k)
    def test_quarantine_three_way_exact(self):
        self.extra();d=M.validate(self.qdoc());self.assertEqual(len(d['rows']),3);self.assertEqual(d['catalog_audit']['quarantined_vci_rows'],1);self.assertIn('KBS_catalog',d['sources']);self.assertNotIn('ZZZ',{r['symbol'] for r in d['rows']})
    def test_missing_kbs_blocks(self):
        self.extra();self.assertRaisesRegex(ValueError,'KBS_CONFIRMATION',self.qdoc,[])
    def test_kbs_different_board_blocks(self):
        self.extra();k=self.kbs();k[0]['exchange']='HNX';self.assertRaisesRegex(ValueError,'KBS_CONFIRMATION',self.qdoc,k)
    def test_kbs_invalid_blocks(self):
        self.extra();k=self.kbs()+[dict(symbol='ZZZ',exchange='unknown',type='stock')];self.assertRaisesRegex(ValueError,'KBS_CONFIRMATION',self.qdoc,k)
    def test_bad_target_symbol_blocks(self):
        self.v.append(dict(symbol='?',exchange='HOSE',type='stock'));self.assertRaisesRegex(ValueError,'INVALID_TARGET_OR_SYMBOL',self.qdoc)
    def test_alternate_target_board_blocks(self):
        self.extra(board='HOSE');self.assertRaisesRegex(ValueError,'INVALID_TARGET_OR_SYMBOL',self.qdoc)
    def test_unknown_symbol_blocks(self):
        self.v.append(dict(symbol='',exchange='unknown',type='stock'));self.assertRaisesRegex(ValueError,'INVALID_TARGET_OR_SYMBOL',self.qdoc)
    def test_real_conflict_not_overridden(self):
        self.extra();self.v[0]['exchange']='HNX';self.assertRaisesRegex(ValueError,'CATALOG_CONFLICT',self.qdoc)
    def test_quarantine_metadata_tamper(self):
        self.extra();d=self.qdoc();d['catalog_audit']['three_way_exact']=False;self.assertRaisesRegex(ValueError,'quarantine',M.validate,d)

    def test_kbs_rights_required(self):
        self.extra();d=self.qdoc()
        with tempfile.TemporaryDirectory() as t:
            self.assertRaisesRegex(ValueError,'KBS_REUSE_NOT_APPROVED',M.publish,t,d,True)
            self.assertFalse(list(Path(t).iterdir()));self.assertIsNotNone(M.publish(t,d,True,True))
    def test_observed_scale_fixture(self):
        import itertools,string
        codes=[''.join(x) for x in itertools.product(string.ascii_uppercase,repeat=3)][:1758]
        s=[dict(symbol=x,exchange=b,type='s') for x,b in zip(codes,['HOSE']*412+['HNX']*299+['UPCOM']*804)]
        k=[dict(r,type='stock') for r in s];v=copy.deepcopy(k)+[dict(symbol=x,exchange='UNKNOWN_BOARD_FIXTURE',type='stock') for x in codes[1515:]]
        i=[dict(code=x,icbLv1=dict(code='T',name='Technology')) for x in codes[:1513]]
        with patch.multiple(M,MIN_REFERENCE=1000,MIN_ICB_COVERAGE=.95):
            d=M.validate(M.collect(s,v,i,self.stamp,k));self.assertEqual(len(d['rows']),1515);self.assertEqual(d['catalog_audit']['quarantined_vci_rows'],243);self.assertEqual(M.summary(d)['icb_matched'],1513)

class ICBScoped(unittest.TestCase):
    setUp=Master.setUp
    def row(self,s,code='N',name='Banks'):
        return dict(code=s,icbLv1=dict(code=code,name=name))
    def doc(self,preview=False):
        return M.collect(self.s,self.v,self.i,self.stamp,allow_icb_conflicts=preview)
    def test_outside_catalog_conflicts_do_not_block(self):
        self.i.extend([self.row('ZZZ'),self.row('ZZZ','T','Technology')]);d=M.validate(self.doc())
        self.assertEqual(M.summary(d)['icb_matched'],3);self.assertEqual(M.icb_check(self.i,{'FPT','VGI','CMG'})[1]['outside_catalog_conflicts'],['ZZZ'])
    def test_identical_duplicate_is_safe(self):
        self.i.append(copy.deepcopy(self.i[0]));self.assertEqual(M.summary(self.doc())['icb_matched'],3)
    def test_partial_subset_is_safe(self):
        self.i.append(self.row('FPT','T','Technology'));d=M.validate(self.doc());self.assertEqual(M.summary(d)['icb_matched'],3)
        self.assertEqual(M.icb_check(self.i,{'FPT','VGI','CMG'})[1]['compatible_partial_symbols'],['FPT'])
    def test_disjoint_partial_paths_not_synthesized(self):
        self.i[0]=self.row('FPT','T','Technology');self.i.append(dict(code='FPT',icbLv2=dict(code='SW',name='Software and Computer Services')))
        self.assertRaisesRegex(ValueError,'ICB_CONFLICTING_ACTIVE',self.doc)
    def test_different_name_same_code_still_conflicts(self):
        self.i.append(self.row('FPT','T','Different label'));self.assertRaisesRegex(ValueError,'ICB_CONFLICTING_ACTIVE',self.doc)
    def test_preview_keeps_conflict_symbol_without_industry(self):
        self.i.append(self.row('FPT'));d=M.validate(self.doc(True));r=next(x for x in d['rows'] if x['symbol']=='FPT')
        self.assertEqual((r['parent'],r['child'],r['mapping'],r['icb']),(U.UNKNOWN,U.NO_CHILD,'icb_conflict',[]));self.assertEqual(M.summary(d)['icb_conflict_symbols'],['FPT']);self.assertEqual(len(d['rows']),3)
        self.assertEqual(len(M.icb_check(self.i,{'FPT','VGI','CMG'})[1]['active_conflicts']['FPT']),2)
    def test_preview_conflict_never_published(self):
        self.i.append(self.row('FPT'));d=self.doc(True)
        with tempfile.TemporaryDirectory() as t:
            self.assertRaisesRegex(ValueError,'ICB_CONFLICT_PUBLICATION_BLOCKED',M.publish,t,d,True);self.assertFalse(list(Path(t).iterdir()))
    def test_coverage_gate_preserved_in_preview(self):
        self.i.extend([self.row('FPT'),self.row('VGI')]);self.assertRaisesRegex(ValueError,'COVERAGE',self.doc,True)
    def test_tampered_conflict_metadata_rejected(self):
        self.i.append(self.row('FPT'));d=self.doc(True);d['icb_conflict_symbols']=[];self.assertRaisesRegex(ValueError,'mapping',M.validate,d)
    def test_old_snapshot_compatible(self):
        d=self.doc();d.pop('icb_conflict_symbols');self.assertEqual(M.validate(d),d)
