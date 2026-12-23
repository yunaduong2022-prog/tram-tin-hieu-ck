import unittest,tempfile,json
from pathlib import Path
import pandas as pd
import investor_data_v3305 as d
D=pd.bdate_range('2025-11-01',periods=20)
def r(date=D[-1],metric='foreign_net',value=1e9,source='CafeF',**kw):
    return dict(date=date.strftime('%Y-%m-%d'),metric=metric,value=value,source=source,scope='HOSE_STOCKS',method='matching',unit='VND',status='final')|kw
class SourceTests(unittest.TestCase):
    def load(self,rows):return d.normalized(rows,D[-1])
    def test_complete(self):
        x=d.flow_summary(self.load([r(dt) for dt in D]),'foreign_net',D,D[-1]);self.assertEqual((x['today'],x['total'],x['coverage']),(1,20,20))
    def test_zero(self):self.assertEqual(d.flow_summary(self.load([r(value=0)]),'foreign_net',D,D[-1])['today'],0)
    def test_missing(self):self.assertIsNone(d.flow_summary(self.load([r(dt) for dt in D[:-1]]),'foreign_net',D,D[-1]))
    def test_incomplete(self):self.assertIsNone(d.flow_summary(self.load([r(dt) for dt in D[1:]]),'foreign_net',D,D[-1])['total'])
    def test_wrong_unit_scope(self):self.assertFalse(self.load([r(unit='ty'),r(scope='ALL'),r(method='total'),r(value=float('nan'))]))
    def test_provisional(self):self.assertIsNone(d.flow_summary(self.load([r(status='provisional')]),'foreign_net',D,D[-1]))
    def test_conflict(self):self.assertFalse(self.load([r(),r(value=2e9)]));self.assertIsNone(d.flow_summary(self.load([r(),r(value=2e9,source='Other')]),'foreign_net',D,D[-1]))
    def test_future(self):self.assertFalse(self.load([r(D[-1]+pd.Timedelta(days=1))]))
    def test_no_mix(self):
        x=self.load([r(dt,source='HOSE' if i<10 else 'CafeF') for i,dt in enumerate(D)]);self.assertIsNone(d.flow_summary(x,'foreign_net',D,D[-1])['total'])
    def test_indices(self):
        def idx(dt,v,**kw):return r(dt,'index',v,'WiData',scope='HNXINDEX',method='index_level',unit='points',**kw)
        rows=self.load([idx(D[-2],100),idx(D[-1],110,status='provisional')]);q=d.index_quote(rows,'HNXINDEX',D[-1]);self.assertAlmostEqual(q['pct'],10);self.assertEqual(q['status'],'provisional');self.assertIsNone(d.index_quote(rows,'HNXINDEX',D[-1]+pd.Timedelta(days=1)))
    def test_archive(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'data/cafef_market_daily';p.mkdir(parents=True);(p/'daily.json').write_text(json.dumps({'records':[r()]}));self.assertEqual(len(d.load(D[-1],Path(t))),1);self.assertEqual(d.audit(Path(t))['cafef_market_daily']['file_count'],1)
    def test_unknown_archive(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'data/cafef_market_daily';p.mkdir(parents=True);(p/'daily.json').write_text(json.dumps({'foreign_net':123}));self.assertEqual(d.load(D[-1],Path(t)),[])
if __name__=='__main__':unittest.main()
