import unittest, tempfile, json, copy, os
from pathlib import Path
from unittest.mock import patch
import pandas as pd
import sector_preview_v33181b28 as P
import sector_master_v33181b2 as M
import sector_universe_v33181 as U
from sector_subindustry_v33181b27 import ISSUER_RULES


def fixture():
    n=ISSUER_RULES['NNC']; h=ISSUER_RULES['HT1']
    rows=[]
    for code,board,path in [('NNC','HOSE',n[1]),('HT1','HOSE',h[1]),('AAA','HOSE',h[1]),('FPT','HOSE',[(1,'T','Technology'),(2,'SW','Software and Computer Services')]),('CMG','HNX',[(1,'T','Technology')]),('VGI','UPCOM',[(1,'T','Technology')]),('ZZZ','HOSE',[])]:
        p,c,s=M.mapping(path)
        if code=='ZZZ':s='icb_conflict'
        rows.append(dict(symbol=code,exchange=board,parent=p,child=c,mapping=s,icb=[list(x) for x in path],security_type='stock',listing_status='unknown'))
    return dict(version=M.VERSION,mapping_revision='V33181B25',observed_date='2026-12-27',observed_at='2026-12-27T19:56:03+07:00',sources=M.BASE_SOURCES,icb_conflict_symbols=['ZZZ'],rows=rows)

class Preview(unittest.TestCase):
    def setUp(self):
        self.doc=fixture(); self.dates=pd.bdate_range(end='2026-12-25',periods=121);self.end=self.dates[-1];self.b=pd.Series(1000+pd.RangeIndex(121),index=self.dates,dtype=float)
        self.raw=pd.DataFrame([{'Mã':c,'Ngày':d,'Giá đóng cửa':10+rate*i,'Khối lượng khớp lệnh':1000+i} for c,rate in [('NNC',.1),('HT1',.05),('AAA',.02),('FPT',.03),('ZZZ',9),('CMG',5)] for i,d in enumerate(self.dates)])
    def calc(self,n=5,raw=None,b=None):return P.calculate(self.doc,self.raw if raw is None else raw,self.end,self.b if b is None else b,n)
    def test_board_and_quarantine(self):
        c=P.catalog(self.doc);self.assertEqual(len(c['rows']),5);self.assertEqual(set(sum(c['parents'].values(),[])),{'NNC','HT1','AAA','FPT'});self.assertNotIn('ZZZ',sum(c['parents'].values(),[]))
    def test_candidates_never_members(self):
        c=P.catalog(self.doc);self.assertEqual(c['rows']['NNC']['state'],'ISSUER_CANDIDATE');self.assertEqual(P.select_members(c,'Vật liệu xây dựng','Đá xây dựng'),[]);self.assertEqual(len(P.select_members(c,'Vật liệu xây dựng')),3)
    def test_existing_child(self):
        c=P.catalog(self.doc);self.assertEqual(P.select_members(c,'Công nghệ – Viễn thông','Công nghệ thông tin'),['FPT'])
    def test_all_periods_exact_returns(self):
        for n in P.PERIODS.values():
            r=self.calc(n);t=P.member_table(r,'Vật liệu xây dựng');self.assertEqual(t.iloc[0]['Mã'],'NNC');self.assertAlmostEqual(t.iloc[0]['% kỳ'],100*(22/(22-.1*n)-1));self.assertEqual(set(t['Mã']),{'NNC','HT1','AAA'})
            a=r['sectors'].set_index('Ngành').loc['Vật liệu xây dựng'];self.assertEqual(a['Mã dẫn đầu'],t.iloc[0]['Mã']);self.assertEqual(a['Rổ'],3)
    def test_missing_prices_retained(self):
        raw=self.raw[~((self.raw['Mã']=='NNC')&(self.raw['Ngày']==self.end))];t=P.member_table(self.calc(raw=raw),'Vật liệu xây dựng');self.assertEqual(len(t),3);self.assertTrue(pd.isna(t.set_index('Mã').loc['NNC','% kỳ']));self.assertEqual(t.iloc[0]['Mã'],'HT1')
    def test_no_end_index(self):
        r=self.calc(b=self.b.iloc[:-1]);self.assertTrue(r['sectors'].empty);self.assertEqual(len(P.member_table(r,'Vật liệu xây dựng')),3)
    def test_missing_whole_session_not_compressed(self):
        raw=self.raw[self.raw['Ngày']!=self.dates[-6]];r=self.calc(raw=raw);self.assertTrue(P.member_table(r,'Vật liệu xây dựng')['% kỳ'].isna().all())
    def test_no_newer_eod_with_old_catalog(self):
        d=copy.deepcopy(self.doc);d['observed_date']='2026-12-24';r=P.calculate(d,self.raw,self.end,self.b,5);self.assertTrue(r['sectors'].empty);self.assertIn('cũ hơn',r['reason'])
    def test_no_mutation(self):
        original=copy.deepcopy(self.doc);self.calc();self.assertEqual(self.doc,original)
    def test_duplicate_conflicting_price_not_ranked(self):
        row=self.raw[(self.raw['Mã']=='NNC')&(self.raw['Ngày']==self.end)].copy();row['Giá đóng cửa']=999;raw=pd.concat([self.raw,row]);self.assertTrue(pd.isna(P.member_table(self.calc(raw=raw),'Vật liệu xây dựng').set_index('Mã').loc['NNC','% kỳ']))
    def test_security_paths(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'catalog.json';p.write_text(json.dumps(self.doc),encoding='utf-8')
            with patch.multiple(M,MIN_REFERENCE=3,MIN_ICB_COVERAGE=.65):
                self.assertRaisesRegex(ValueError,'loopback',P.load_private,p,'0.0.0.0')
                self.assertRaisesRegex(ValueError,'outside',P.load_private,p,'127.0.0.1',Path(t))
                self.assertEqual(P.load_private(p,'127.0.0.1')['rows'],self.doc['rows'])
    def test_no_env_no_preview(self):
        with patch.dict(os.environ,{},clear=True):self.assertIsNone(P.configured(None))
    def test_gates_unchanged(self):
        with tempfile.TemporaryDirectory() as t, patch.multiple(M,MIN_REFERENCE=3,MIN_ICB_COVERAGE=.65):
            self.assertRaisesRegex(ValueError,'ICB_CONFLICT_PUBLICATION_BLOCKED',M.publish,t,self.doc,True,True)
            self.assertFalse(list(Path(t).iterdir()))

if __name__=='__main__':unittest.main()
