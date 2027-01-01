import copy, os, tempfile, unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import Mock, patch
import morning_note_catchup_v1j3 as c
import morning_note_twostage_v1j2 as v
from test_morning_note_v1j2_twostage import DAY,E,M,F,payload

class Catchup(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.store=v.Store(local=self.root/'stages');self.archive=self.root/'archive'
        self.flags=patch.dict(os.environ,{'MIN_MN_AUTO_PUBLISH_ENABLED':'true','MIN_MN_DISTRIBUTION_CONFIRMED':'true'});self.flags.start();self.addCleanup(self.flags.stop)
    def run_at(self,now,collector):return c.run(self.store,self.archive,now_fn=lambda:now,collector=collector)['status']
    def test_midnight_missing_evening(self):
        n=v.at('2026-12-30T00:30:00+07:00');col=Mock(return_value=(payload(),n))
        self.assertEqual(c.target(n),DAY);self.assertEqual(self.run_at(n,col),'EVENING SAVED');self.assertEqual(self.run_at(n,col),'SKIP: evening exists');self.assertEqual(col.call_count,1)
        self.assertEqual(c.preview(self.root/'stages',DAY,n)[2],'evening')
    def test_normal_two_calls(self):
        col=Mock(side_effect=[(payload(),E),(payload(),M)])
        self.assertEqual(self.run_at(E,col),'EVENING SAVED');self.assertEqual(self.run_at(M,col),'MORNING SAVED; final not due');self.assertEqual(self.run_at(F,col),'FINAL SAVED');self.assertEqual(col.call_count,2)
        self.assertTrue((self.archive/f'{DAY}.json').exists());self.assertIn('immutable',self.run_at(F,col))
    def test_late_without_evening(self):
        n=v.at('2026-12-30T09:00:00+07:00');p=payload()
        for k in v.INTL:p['quotes'][k]['observed_at']=n.isoformat()
        p['groups']['world'][0]['published_at']='2026-12-30T08:15:00+07:00'
        col=Mock(return_value=(p,n));self.assertEqual(self.run_at(n,col),'FINAL SAVED');self.assertEqual(col.call_count,1)
        self.assertIsNone(self.store.get(DAY,'evening'))
        from morning_note_history_v1h1 import load_day
        out=load_day((self.archive,),DAY,n);self.assertIsNotNone(out);self.assertEqual(out['cutoff'],n);self.assertIn('09:00',out['status'])
        self.assertIsNone(load_day((self.archive,),DAY,F))
    def test_morning_missing_evening_before_cutoff(self):
        col=Mock(return_value=(payload(),M));self.assertIn('final not due',self.run_at(M,col));self.assertEqual(self.run_at(F,col),'FINAL SAVED');self.assertEqual(col.call_count,1)
    def test_retry_limit_and_cooldown(self):
        col=Mock(side_effect=TimeoutError('offline'))
        for i in range(3):
            with self.assertRaises(TimeoutError):self.run_at(E+timedelta(minutes=30*i),col)
            if i<2:self.assertIn('cooldown',self.run_at(E+timedelta(minutes=30*i+1),col))
        self.assertIn('retry limit',self.run_at(E+timedelta(minutes=90),col));self.assertEqual(col.call_count,3)
    def test_disabled_publish_and_gate(self):
        p=payload();p['facts'][2]=('GT khớp lệnh HOSE','10.297 tỷ','VNINDEX');col=Mock(return_value=(p,M))
        self.run_at(M,col)
        with patch.dict(os.environ,{'MIN_MN_AUTO_PUBLISH_ENABLED':'false'}):self.assertIn('disabled',self.run_at(F,col))
        with self.assertRaisesRegex(ValueError,'Whole-HOSE'):self.run_at(F,col)
        self.assertFalse(self.archive.exists());self.assertEqual(col.call_count,1)
    def test_old_date_not_reconstructed_and_weekend(self):
        n=v.at('2026-12-30T21:00:00+07:00');self.assertEqual(c.target(n),date(2026,12,31))
        with self.assertRaises(ValueError):v.schedule_check('morning',DAY,n,catchup=True)
        col=Mock();self.assertIn('non-trading',self.run_at(v.at('2026-12-26T09:00:00+07:00'),col));col.assert_not_called()
    def test_lock_and_workflow(self):
        with c.local_lock(self.root/'lock') as a:
            self.assertTrue(a)
            with c.local_lock(self.root/'lock') as b:self.assertFalse(b)
        w=(Path(__file__).resolve().parents[1]/'.github/workflows/min_morning_note_v1b.yml').read_text()
        self.assertIn('MIN_MN_V1J3_ENABLED',w);self.assertIn('0,30 15-23',w);self.assertIn('morning_note_catchup_v1j3',w)
