import copy,unittest,datetime as dt
import pandas as pd
import sector_subindustry_v33181b35a as A
import sector_subindustry_v33181b35 as B
import sector_preview_v33181b28 as P
from sector_subindustry_rules_v33181b35a import RULES,CONTEXTS
from test_sector_subindustry_v33181b35 import row

def fixture_rows():
    out=[]
    for c in ['CHP','SJD','SBH','HJS','TBC','VCB','BID','CTG','ACB','KLB','VIC','HPG']:
        i,_,_=RULES[c];out.append(row(c,CONTEXTS[i][1]))
    out += [row('ZZQ',B.ELECTRIC),row('GEG',B.ELECTRIC),row('GHC',B.ELECTRIC),row('SSI',((1,'8000','Tài chính'),(2,'8700','Dịch vụ tài chính'),(3,'8770','Dịch vụ tài chính'),(4,'8777','Môi giới chứng khoán')))]
    return {'observed_date':'2026-12-29','rows':out}

class B35A(unittest.TestCase):
    def setUp(self):self.doc=fixture_rows();self.cat=A.catalog(self.doc,review_day=A.REVIEW_DATE)
    def test_partition(self):
        old=copy.deepcopy(self.doc);p=P.catalog(self.doc)
        for parent,syms in p['parents'].items():self.assertEqual(A.members(self.cat,parent,A.ALL),sorted(syms))
        self.assertEqual(old,self.doc)
    def test_electric(self):
        for c in ['CHP','SJD','SBH','HJS','TBC']:self.assertEqual(self.cat['rows'][c]['child'],'Thủy điện');self.assertEqual(self.cat['rows'][c]['state'],'SOURCE_RESEARCH')
        self.assertEqual(self.cat['rows']['GHC']['child'],'Điện đa nguồn');self.assertEqual(self.cat['rows']['GEG']['child'],'Điện đa nguồn')
    def test_bank_and_unsplit(self):
        self.assertEqual(A.members(self.cat,'Ngân hàng','Ngân hàng Nhà nước chi phối'),['BID','CTG','VCB'])
        self.assertEqual(self.cat['rows']['ACB']['state'],'EDITORIAL_CANDIDATE');self.assertEqual(A.options(self.cat,'Chứng khoán'),[A.ALL]);self.assertEqual(self.cat['rows']['SSI']['child'],A.UNSPLIT)
        self.assertEqual(A.label(self.cat,'Ngân hàng',A.ALL),'Toàn ngành (5 mã)')
    def test_no_guess_and_context(self):
        self.assertEqual(self.cat['rows']['ZZQ']['child'],A.PENDING)
        self.assertEqual(A.classify(row('CHP',B.MATERIALS),A.REVIEW_DATE)['child'],A.PENDING)
        self.assertEqual(A.classify(row('CHP',B.ELECTRIC),A.REVIEW_DATE+dt.timedelta(days=91))['child'],A.PENDING)
        self.assertEqual(A.classify(row('CHP',B.ELECTRIC,'HNX'),A.REVIEW_DATE)['child'],'Thủy điện')
        self.assertEqual(A._classify_b35b(next(r for r in self.doc['rows'] if r['symbol']=='HPG'),A.REVIEW_DATE)['state'],'MULTI_BUSINESS_REVIEW')
    def test_metrics_exact_ratio_and_coverage(self):
        df=pd.DataFrame({'% kỳ':[2.,4.,None],'RS kỳ':[3.,5.,None],'GTGD TB (tỷ)':[20.,30.,None],'GTGD trước':[10.,30.,None]},index=['A','B','C'])
        m=A.group_metrics({'stocks':df},['A','B','C'],'Thủy điện');self.assertEqual(m['% kỳ'],3.);self.assertEqual(m['RS kỳ'],4.);self.assertEqual(m['GTGD tăng (%)'],25.);self.assertEqual(m['Độ phủ'],'2/3')
        self.assertTrue(pd.isna(A.group_metrics({'stocks':df},['A','B','C','D'],'Thủy điện')['% kỳ']))
        self.assertTrue(pd.isna(A.group_metrics({'stocks':df},['A','B'],A.PENDING)['% kỳ']))
        self.assertTrue(pd.isna(A.group_metrics({'stocks':df,'reason':'stale'},['A','B'],'Thủy điện')['% kỳ']))
    def test_missing_preserved(self):
        m=A.group_metrics({'stocks':pd.DataFrame()},['A','B'],'Thủy điện');self.assertEqual(m['Độ phủ'],'0/2');self.assertTrue(pd.isna(m['% kỳ']))
    def test_display(self):
        x=pd.DataFrame({'% kỳ':[0.,None,1.2],'Vốn hóa':[1.,None,2.],'valid':[3,1,2]});y=A.display_missing(x)
        self.assertEqual(y['% kỳ'].tolist(),['+0.00','—','+1.20']);self.assertEqual(y['valid'].tolist(),[3,1,2]);self.assertTrue(pd.isna(x.iloc[1]['% kỳ']))
    def test_audit(self):
        for r in A.coverage(self.doc,A.REVIEW_DATE):self.assertEqual(r['total'],sum(r[k] for k in ('grouped','pending','unsplit','excluded')))
    def test_comparison(self):
        self.assertTrue(A.groups_table({'stocks':pd.DataFrame()},self.cat,'Chứng khoán').empty)
        t=A.groups_table({'stocks':pd.DataFrame()},self.cat,'Điện');self.assertEqual(t['Số mã'].sum(),len(A.members(self.cat,'Điện',A.ALL)))
    def test_heatmap_context(self):
        import sector_unified_v33181b30 as U
        from unittest.mock import patch
        with patch.object(A,'current_catalog',return_value=self.cat):c=U.heatmap_context(self.doc,{'quotes':{}})
        self.assertEqual(c['research_children']['CHP'],'Thủy điện');self.assertNotIn('SSI',c['research_children'])
        self.assertIsNone(c['quotes']['CHP']['pct'])
    def test_rule_context_unique(self):
        for c,(i,label,url) in RULES.items():
            p,path=CONTEXTS[i];self.assertEqual(row(c,path)['parent'],p);self.assertTrue(label)
