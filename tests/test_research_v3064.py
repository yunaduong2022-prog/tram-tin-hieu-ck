import sys,tempfile,unittest,importlib.util,ast
from pathlib import Path
from datetime import date
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import stock_financial_history_v3063 as F
import stock_research_dashboard_v3064 as D
from stock_research_export_v3064 import build_model
from archive_research_v3064 import archive
ASOF=date(2026,12,10)
class Dashboard(unittest.TestCase):
    def test_idc_metrics(self):
        rows=F.source_rows('IDC',ROOT/'data','quarterly.csv',ASOF)
        p,t,q,y=D.period_metrics(rows,F.window(ASOF))
        self.assertEqual(p,'2026-Q3');self.assertAlmostEqual(t['revenue_vnd']/1e9,7991.727162,5);self.assertAlmostEqual(t['profit_vnd']/1e9,2081.611031,5)
        self.assertAlmostEqual(t['parent_profit_vnd']/1e9,1822.35,2);self.assertAlmostEqual(q['parent_profit_vnd'],-41.46,2)
        self.assertNotEqual(y['profit_vnd'],y['parent_profit_vnd'])
    def test_missing_and_zero(self):
        rows=[dict(period='2026-Q1',revenue_vnd=0,parent_profit_vnd=0,profit_vnd=0)]
        self.assertEqual(D.aggregate(rows,['2026-Q1'])['profit_vnd'],0)
        self.assertIsNone(D.aggregate(rows,['2026-Q1','2026-Q2'])['profit_vnd']);self.assertIsNone(D.yoy(2,0));self.assertIsNone(D.yoy(2,-1));self.assertEqual(D.yoy(0,1),-100)
    def test_year_only_complete(self):
        rows=[dict(period=f'2025-Q{q}',revenue_vnd=1,parent_profit_vnd=2,profit_vnd=None) for q in range(1,5)]
        a=D.annual_rows(rows,ASOF)[-1];self.assertEqual(a['revenue_vnd'],4);self.assertEqual(a['parent_profit_vnd'],8);self.assertIsNone(a['profit_vnd']);self.assertEqual(a['period'],'2025')
    def test_extract_preserve_and_warning(self):
        text='IDC có hơn 7.000 tỷ đồng tiền mặt. Lợi nhuận giảm nhẹ. Kỳ vọng khai thác từ quý I/2027.'
        self.assertEqual(D.highlights(text)[0][0],'hơn 7.000 tỷ đồng');self.assertIn('quý I/2027',D.milestones(text)[0][0]);self.assertTrue(D.note_review(text,{'parent_profit_vnd':-41.5}));self.assertFalse(D.note_review('Không có nhận định',{'parent_profit_vnd':-41.5}))
    def test_archive_no_overwrite_or_script(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'nhan_dinh_ma').mkdir();(root/'nhan_dinh_ma/IDC.md').write_text('## Luận điểm đầu tư\nA\n## Rủi ro\nB\n## Kịch bản\nPRIVATE',encoding='utf8')
            f=archive('IDC','2025-12-10',root);self.assertNotIn('PRIVATE',f.read_text());self.assertEqual(D.archive_notes('IDC',root,ASOF)[0][1]['thesis'],'A')
            with self.assertRaises(FileExistsError):archive('IDC','2025-12-10',root)
    def test_sector_source_and_conflict(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);p=root/'stock_sector_facts_v3064';p.mkdir();(p/'IDC.csv').write_text('metric,value,period,published,source,url\nQuỹ đất thương phẩm (ha),100,Q3/2026,2026-10-30,BCTC,https://example.com/a\nTỷ lệ lấp đầy (%),90,Q3/2026,2026-12-11,BCTC,https://example.com/b\n',encoding='utf8')
            self.assertEqual(len(D.sector_rows('IDC',root,ASOF,'kcn')),1);self.assertEqual(D.sector_key('IDC',{}),'kcn')
    def test_valuations_separate(self):
        rows=[dict(period=f'2025-Q{q}',pe_vietcap=q,pe_ssi=q*10) for q in range(1,5)]
        out=D.valuation_stats(rows,'pe',ASOF);self.assertEqual(out[0]['Trung vị'],2.5);self.assertEqual(out[2]['Trung vị'],25)
    def test_export_evidence(self):
        m=dict(sources=[],code='IDC',name='IDICO',asof=str(ASOF),sections=[('LUẬN ĐIỂM',[('','A')]),('RỦI RO',[('','B')])],growth=[],forecasts=[])
        x=build_model(m,{},dict(parent_profit_vnd=-41.5,profit_vnd=None,revenue_vnd=0),'2026-Q3');self.assertEqual(len(x['metrics']),2);self.assertIn('Vietcap',str(x['sources']));self.assertEqual(x['sections'],m['sections'])
        if importlib.util.find_spec('PIL'):
            from client_presentation_v30553 import png
            self.assertTrue(png(x).startswith(b'\x89PNG'))
    def test_layout(self):
        src=(ROOT/'stock_onepage_v3060.py').read_text();ast.parse(src);self.assertIn('st.tabs(["Tổng quan", "Tài chính", "Luận điểm"',src);self.assertIn('render_peers(code,groups,root,frames_d,asof_prices)',src)
if __name__=='__main__':unittest.main()
