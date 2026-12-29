import copy, datetime as dt, unittest
from pathlib import Path
import pandas as pd
import sector_subindustry_v33181b35a as A
import sector_subindustry_v33181b35 as B
import sector_subindustry_rules_v33181b35b as R
import sector_preview_v33181b28 as P
from test_sector_subindustry_v33181b35 import row

class B35B(unittest.TestCase):
    def test_sources_and_expiry(self):
        for code,(i,child,url,exposures) in R.SOURCES.items():
            for board in ('HOSE','HNX'):
                r=row(code,R.CONTEXTS[i][1],board)
                z=A.classify(r,A.REVIEW_DATE)
                self.assertEqual(z['child'],child,code); self.assertEqual(z['source'],url)
                self.assertEqual(z['state'],'SOURCE_RESEARCH');self.assertEqual(z['exposures'],exposures)
                self.assertNotEqual(A.classify(r,A.REVIEW_DATE+dt.timedelta(days=91))['source'],url)
    def test_candidates_context_and_partition(self):
        rows=[]
        for code,(i,label) in R.CANDIDATES.items():
            parent,path=R.CONTEXTS[i];r=row(code,path);rows.append(r)
            # Test the B35B baseline, not later evidence upgrades (e.g. PHR in B35D).
            z=A._classify_b35b(r,A.REVIEW_DATE);self.assertEqual(z['child'],label,code);self.assertEqual(z['state'],'EDITORIAL_CANDIDATE')
            bad=copy.deepcopy(r);bad['mapping']='icb_conflict';self.assertTrue(A.classify(bad,A.REVIEW_DATE)['state'].startswith('EXCLUDED_'))
            bad=copy.deepcopy(r);bad['icb']=B.ELECTRIC if parent!='Điện' else B.MATERIALS
            self.assertNotEqual(A.classify(bad,A.REVIEW_DATE)['source'],z['source'])
        doc={'observed_date':'2026-12-29','rows':rows};old=copy.deepcopy(doc);cat=A.catalog(doc,None,A.REVIEW_DATE)
        for p,codes in P.catalog(doc)['parents'].items():self.assertEqual(A.members(cat,p,A.ALL),sorted(codes))
        self.assertEqual(doc,old)
        self.assertEqual(len(A.review_queue(cat)),len(rows))
    def test_missing_and_coverage(self):
        r={'stocks':pd.DataFrame({'% kỳ':[1.,2.,None], 'RS kỳ':[2.,3.,None], 'GTGD TB (tỷ)':[1.,None,None],'GTGD trước':[1.,None,None]},index=['A','B','C'])}
        m=A.group_metrics(r,['A','B','C'],'Điện');self.assertEqual(m['% kỳ'],1.5);self.assertTrue(pd.isna(m['GTGD tăng (%)']))
        self.assertIn('cần thêm 1 mã',A.coverage_message({'Độ phủ':'8/14'},14,'Độ phủ'))
        self.assertIn('chỉ có 1 mã',A.coverage_message({'Độ phủ':'1/1'},1,'Độ phủ'))
        self.assertIn('0/2',A.coverage_message({'Độ phủ':'0/2'},2,'Độ phủ'))
    def test_summary(self):
        doc={'observed_date':'2026-12-29','rows':[row('S4A',B.ELECTRIC),row('ZZQ',B.ELECTRIC)]}
        cat=A.catalog(doc,None,A.REVIEW_DATE);s=A.classification_summary(cat).iloc[0];self.assertEqual(s['Số mã'],2);self.assertEqual(s['Có nhóm'],1);self.assertEqual(s['Chờ rà soát'],1);self.assertEqual(s['Độ phủ phân nhóm (%)'],50)
        t=A.groups_table({'stocks':pd.DataFrame()},cat,'Điện');self.assertEqual(t.iloc[-1]['Nhóm con MIN'],A.PENDING)
        self.assertEqual(A.review_queue(cat)['Mã'].tolist(),['ZZQ'])
    def test_ui_order_and_count_format(self):
        from min_table_alignment_v33181b31 import sector_display
        t=sector_display(pd.DataFrame({'Số mã':[14],'RS kỳ':[1.234]}),{'RS kỳ'}).to_html()
        self.assertIn('>14</td>',t);self.assertIn('>+1.23</td>',t)
        src=Path('sector_preview_ui_v33181b28.py').read_text(encoding='utf-8');s=src[src.index('def sectors('):src.index('def stock(')]
        self.assertLess(s.index('Sức mạnh ngành con · so sánh'),s.index('_members(st,t,'));self.assertIn('Kiểm định phân ngành con · độc lập với EOD',s)
