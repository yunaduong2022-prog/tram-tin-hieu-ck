import datetime as dt
import unittest
from ssi_eod_v3322 import bar,parse,classify,TZ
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
