import ast,tempfile,unittest,sys
from pathlib import Path
from datetime import date
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import stock_onepage_v3060 as S

class OnePage(unittest.TestCase):
    def test_manual_notes_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=Path(tmp);(r/'stock_research').mkdir();(r/'stock_research/GVR.json').write_text('{"thesis":["old AI"]}')
            self.assertFalse(S.manual_notes('GVR',r)['thesis'])
            (r/'stock_manual_notes').mkdir();(r/'stock_manual_notes/GVR.md').write_text('## Cập nhật\n2025-01-01\n## Luận điểm đầu tư\n**Nội dung của tôi**\n## Rủi ro\nRủi ro riêng\n## Nguồn tham khảo\nBCTC',encoding='utf8')
            n=S.manual_notes('gvr',r);self.assertEqual(n['thesis'],'**Nội dung của tôi**');self.assertEqual(n['risks'],'Rủi ro riêng');self.assertEqual(n['sources'],'BCTC');self.assertFalse(S.manual_notes('VRE',r)['thesis'])
    def test_invalid_code(self):
        with self.assertRaises(ValueError):S.manual_notes('../GVR')
    def test_gvr_preserves_verified_growth(self):
        rows,refs=S.growth_rows('GVR',asof=date(2026,12,10))
        self.assertEqual(dict(rows)['Q3/26'],75.9);self.assertTrue(any('TCBS' in s for s,d in refs))
    def test_all_chart_branches(self):
        src=(ROOT/'app.py').read_text();fn=next(n for n in ast.parse(src).body if isinstance(n,ast.FunctionDef) and n.name=='page_stock')
        s=ast.get_source_segment(src,fn);self.assertNotIn('Không gian phân tích',s);self.assertNotIn('render_research(',s)
        self.assertGreater(s.rindex('_company_profile_below_chart()'),s.index('make_chart('))
        self.assertIn('if _is_index:\n            return',s)
        def check(body):
            for i,n in enumerate(body):
                if isinstance(n,ast.FunctionDef):continue
                if isinstance(n,ast.Return):self.assertTrue(i and isinstance(body[i-1],ast.Expr) and ast.unparse(body[i-1])=='_company_profile_below_chart()')
                for attr in ('body','orelse','finalbody'):
                    v=getattr(n,attr,None)
                    if isinstance(v,list):check(v)
                for h in getattr(n,'handlers',[]):check(h.body)
        check(fn.body)
    def test_ai_disabled(self):
        s=(ROOT/'.github/workflows/min_research_search_v30561.yml').read_text();self.assertNotIn('schedule:',s);self.assertNotIn('OPENAI_API_KEY',s)
        s=(ROOT/'.github/workflows/min_research_collect_v3051.yml').read_text();self.assertNotIn('OPENAI_API_KEY',s);self.assertNotIn('ai_draft:',s);self.assertIn('research_pipeline_v3055.py',s)
    def test_no_auto_thesis_in_new_ui(self):
        s=(ROOT/'stock_onepage_v3060.py').read_text();self.assertNotIn('from research_ui_v30552 import render',s);self.assertNotIn('from research_ui_v30552 import build',s);self.assertNotIn("notes.get('thesis'",s);self.assertIn('manual_notes(code,root)',s)
if __name__=='__main__':unittest.main()
