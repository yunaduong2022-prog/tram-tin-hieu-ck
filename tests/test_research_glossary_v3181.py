import unittest,ast
from pathlib import Path
from research_glossary_v3181 import TERMS,show_glossary,caption_text
ROOT=Path(__file__).resolve().parents[1]
class Glossary(unittest.TestCase):
    def test_cfo(self):
        self.assertIn('Dòng tiền thuần từ hoạt động kinh doanh',caption_text('cash'))
        self.assertIn('CFO/LNST',caption_text('cash'))
    def test_valuation(self):
        for term in ('EPS','TTM','P/E','P/B','ROE','ROA','BVPS','SD','P50'):
            self.assertIn('**'+term+':**',caption_text('valuation'))
    def test_render(self):
        class Fake:
            def __init__(self):self.notes=[]
            def caption(self,s):self.notes.append(s)
        f=Fake()
        for group in TERMS:show_glossary(f,group)
        self.assertEqual(len(f.notes),len(TERMS));self.assertTrue(all(s.startswith('**Giải thích thuật ngữ:**') for s in f.notes))
    def test_unique_terms(self):
        for group,terms in TERMS.items():
            self.assertEqual(len(terms),len(set(k for k,v in terms)))
            self.assertTrue(all(k and v for k,v in terms))
    def test_integrations(self):
        for name,groups in {'stock_research_unified_v3172.py':('summary','business','financial','cash','flow','broker','risk'),'stock_onepage_v3060.py':('financial','cash','flow','broker'),'valuation_refinement_v3176.py':('valuation',),'app.py':('score','technical','backtest')}.items():
            tree=ast.parse((ROOT/name).read_text(encoding='utf-8-sig'))
            actual={n.args[1].value for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='show_glossary' and len(n.args)==2 and isinstance(n.args[1],ast.Constant)}
            self.assertTrue(set(groups)<=actual,name)
if __name__=='__main__':unittest.main()
