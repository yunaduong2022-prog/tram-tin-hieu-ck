import unittest,sys,ast
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from stock_profile_ui_v3062 import sections,compact_markdown,facts_html
class CompactProfile(unittest.TestCase):
    def test_script_hidden(self):
        raw='# Tiêu đề dài\nLuận điểm gốc\nĐiểm rủi ro chính là thuế quan.\n## Nguồn tham khảo\nBCTC\n## Kịch bản nói chi tiết cổ phiếu IDC\n[1. Mở đầu] riêng tư\n### Lời dẫn\nKhông hiện\n## Rủi ro\nKhông hiện tiếp'
        p=sections(raw);self.assertEqual(p['thesis'],'**Tiêu đề dài**\nLuận điểm gốc');self.assertIn('thuế quan',p['risks']);self.assertEqual(p['sources'],'BCTC');self.assertNotIn('riêng tư',str(p));self.assertNotIn('Không hiện',str(p))
    def test_structured(self):
        p=sections('## Luận điểm đầu tư\n**A**\n## Rủi ro\nB\n## Kịch bản\nC');self.assertEqual(p['thesis'],'**A**');self.assertEqual(p['risks'],'B')
    def test_numbered_risk_heading(self):
        p=sections("## [Phần 4: Rủi Rơ Cần Theo Dõi]\nRủi ro gốc");self.assertEqual(p['risks'],'Rủi ro gốc')
    def test_no_invented_risk(self):
        self.assertEqual(sections('Nhận định gốc')['risks'],'')
    def test_compact_heading_and_escape(self):
        self.assertEqual(compact_markdown('# Tiêu đề'), '**Tiêu đề**');self.assertIn('&lt;script&gt;',facts_html([('<script>','x')]));self.assertNotIn('<script>',facts_html([('<script>','x')]))
    def test_profile_uses_parsed_export(self):
        s=(ROOT/'stock_onepage_v3060.py').read_text();self.assertIn('else sections(shared)',s);self.assertNotIn('st.markdown(shared)',s);self.assertIn("('RỦI RO','risks')",s);self.assertIn('render_peers(code,groups,root,frames_d,asof_prices)',s)
    def test_layout(self):
        s=(ROOT/'app.py').read_text();f=next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name=='page_stock');t=ast.get_source_segment(s,f);self.assertIn('events=_upcoming_events_below_chart',t);self.assertIn('nonlocal _events_done',t);self.assertIn('Phân tích kỹ thuật chi tiết & Backtest',t)
        u=(ROOT/'stock_research_unified_v3172.py').read_text();self.assertLess(u.index("anchor(st,'broker')"),u.index('if events is not None:events()'));self.assertLess(u.index('if events is not None:events()'),u.index("anchor(st,'thesis')"))
if __name__=='__main__':unittest.main()
