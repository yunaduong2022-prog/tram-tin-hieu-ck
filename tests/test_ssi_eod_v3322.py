import datetime as dt
import unittest
from ssi_eod_v3322 import bar,parse,classify,TZ,expansion_allowed
DAY=dt.date(2026,12,29)
PRIOR=[dt.date(2026,12,d) for d in (22,23,24,25,28)]
B=(10,11,9,10,100)
class EODTests(unittest.TestCase):
    def setUp(self): self.old={d:B for d in PRIOR};self.new={**self.old,DAY:B}
    def test_append(self): self.assertEqual(classify(self.old,self.new,DAY,PRIOR),'APPEND_CANDIDATE_REVIEW_REQUIRED')
    def test_missing(self): self.assertEqual(classify(self.old,self.old,DAY,PRIOR),'TARGET_MISSING')
    def test_price(self): self.new[PRIOR[0]]=(11,12,10,11,100);self.assertEqual(classify(self.old,self.new,DAY,PRIOR),'PRICE_MISMATCH')
    def test_volume(self): self.new[PRIOR[0]]=(*B[:4],101);self.assertEqual(classify(self.old,self.new,DAY,PRIOR),'VOLUME_MISMATCH')
    def test_overlap(self): del self.new[PRIOR[0]];self.assertEqual(classify(self.old,self.new,DAY,PRIOR),'INSUFFICIENT_RECENT_OVERLAP')
    def test_target(self): self.assertEqual(classify(self.new,self.new,DAY,PRIOR),'EXISTING_TARGET_MATCH')
    def test_conflict(self): self.old[DAY]=(*B[:4],101);self.assertEqual(classify(self.old,self.new,DAY,PRIOR),'TARGET_CONFLICT')
    def test_bad(self): self.assertEqual(classify(self.old,self.new,DAY,PRIOR,True),'BASELINE_INVALID')
    def test_parse(self):
        t=int(dt.datetime.combine(DAY,dt.time.min,TZ).timestamp());p=dict(zip('tohlcv',[[v] for v in (t,*B)]));self.assertEqual(parse(p,DAY,DAY),{DAY:B})
    def test_invalid(self):
        for row in [(10,8,9,10,100),(10,11,9,10,-1),(10,11,9,10,1.5)]:
            with self.assertRaises(ValueError):bar(row)

class ExpansionTests(unittest.TestCase):
    def results(self,pvs='INSUFFICIENT_RECENT_OVERLAP',hpg='APPEND_CANDIDATE_REVIEW_REQUIRED',phr='EXISTING_TARGET_MATCH'):
        return [('HPG',hpg,''),('PHR',phr,''),('PVS',pvs,'')]
    def test_transfer_overlap_isolated(self): self.assertTrue(expansion_allowed(self.results()))
    def test_all_pass(self): self.assertTrue(expansion_allowed(self.results('EXISTING_TARGET_MATCH')))
    def test_reference_failure_blocks(self):
        self.assertFalse(expansion_allowed(self.results(hpg='INSUFFICIENT_RECENT_OVERLAP')))
        self.assertFalse(expansion_allowed(self.results(phr='VOLUME_MISMATCH')))
    def test_transfer_other_failures_block(self):
        for status in ('HTTP_403','HTTP_429','SOURCE_ERROR','PRICE_MISMATCH','VOLUME_MISMATCH','TARGET_MISSING','BASELINE_INVALID','TARGET_CONFLICT'):
            self.assertFalse(expansion_allowed(self.results(status)),status)
    def test_missing_controls_block(self): self.assertFalse(expansion_allowed(self.results()[:2]))
    def test_transfer_not_approved(self):
        old={d:B for d in PRIOR[2:]}; new={**old,DAY:B}
        self.assertEqual(classify(old,new,DAY,PRIOR),'INSUFFICIENT_RECENT_OVERLAP')

class TransferCalendarTests(unittest.TestCase):
    def test_all_roster(self):
        from listing_transfer_20261228 import CODES
        from ssi_eod_v3322 import prior_for_symbol
        expected=[dt.date(2026,12,d) for d in (28,23,22,21,18)]
        self.assertEqual(len(CODES),299)
        for s in CODES: self.assertEqual(prior_for_symbol(s,DAY),expected)
    def test_other_symbols(self):
        from ssi_eod_v3322 import prior_for_symbol
        for s in ('HPG','PHR'): self.assertEqual(prior_for_symbol(s,DAY),list(reversed(PRIOR)))
    def test_pause_exclusion_and_conflict(self):
        from ssi_eod_v3322 import exclude_transfer_pause
        d=dt.date(2026,12,24); zero=(*B[:4],0)
        self.assertEqual(exclude_transfer_pause('PVS',{d:zero},lambda r:r[4]),{})
        self.assertEqual(exclude_transfer_pause('HPG',{d:zero},lambda r:r[4]),{d:zero})
        with self.assertRaisesRegex(ValueError,'TRANSFER_PAUSE_VOLUME_CONFLICT'):
            exclude_transfer_pause('PVS',{d:B},lambda r:r[4])
    def test_five_still_required(self):
        from ssi_eod_v3322 import prior_for_symbol
        prior=prior_for_symbol('PVS',DAY); old={d:B for d in prior}; new={**old,DAY:B}
        self.assertEqual(classify(old,new,DAY,prior),'APPEND_CANDIDATE_REVIEW_REQUIRED')
        del new[prior[-1]]
        self.assertEqual(classify(old,new,DAY,prior),'INSUFFICIENT_RECENT_OVERLAP')
