import ast
from contextlib import nullcontext
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from research_easy_read_v3313 import position_text, POSITION

class Block:
    def __init__(self, st, name): self.st=st; self.name=name; self.children=[]
    def __enter__(self): self.st.stack.append(self); return self
    def __exit__(self,*args): self.st.stack.pop()
    def container(self, **kw):
        with self: return self.st.container(**kw)
class Fake:
    def __init__(self): self.root=Block(self,'root'); self.stack=[self.root]
    def container(self, **kw):
        b=Block(self,kw.get('key','container')); self.stack[-1].children.append(b); return b
    def empty(self): return self.container(key='summary-placeholder')

class EasyReadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source=(ROOT/'app.py').read_text(encoding='utf-8-sig'); tree=ast.parse(source)
        cls.page=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='page_stock')
        cls.source=ast.get_source_segment(source,cls.page)
    def test_all_existing_states(self):
        for k in POSITION:
            result=position_text({'status':k},fresh=True)
            self.assertEqual(result,'Đọc nhanh: '+POSITION[k]); self.assertNotIn('tín hiệu mua',result)
    def test_missing_stale_and_unknown(self):
        for ctx in [None,{}, {'status':'unknown'}, {'status':[]}, {'status':'breakout'}]:
            self.assertIn('chưa đủ dữ liệu',position_text(ctx,fresh=False))
        self.assertIn('chưa xác định',position_text({'status':'unknown'},fresh=True))
        self.assertIn('chưa xác định',position_text({'status':[]},fresh=True))
    def test_actual_root_order_and_non_phr_scope(self):
        # Execute the actual root allocation statements with a small container double.
        # This tests display allocation order, not Streamlit browser rendering.
        body=self.page.body
        start=next(i for i,n in enumerate(body) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_min3313_chart_root' for t in n.targets))
        root_nodes=body[start:start+4]
        self.assertIsInstance(root_nodes[-1],ast.If)
        quick=next(n for n in body if isinstance(n,ast.With) and 'summary_slot =' in ast.unparse(n))
        chart=next(n for n in body if isinstance(n,ast.With) and 'min3194_chart_workspace' in ast.unparse(n))
        self.assertIn('_min3313_chart_root',ast.unparse(chart.items[0].context_expr))
        self.assertIn('anchor(st, \'technical\')',ast.unparse(chart))
        for symbol,is_index,unified in [('PHR',False,True),('HPG',False,False),('VNINDEX',True,False),('PHR',False,False)]:
            st=Fake(); ns={'st':st,'code':symbol,'_is_index':is_index,'_phr_unified':lambda c: unified,'nav':lambda *a:None,'_phr_nav':[],'_render_phr_summary':lambda *a:None,'_min3313_nullcontext':nullcontext,'_min3178_compact':symbol=='PHR'}
            exec(compile(ast.Module(body=root_nodes+[quick],type_ignores=[]),'<layout>','exec'),ns)
            names=[c.name for c in st.root.children]
            if unified:
                self.assertEqual(names,['min3313_chart_first','min3313_quick_after_chart','summary-placeholder'])
                self.assertEqual(st.root.children[1].children[0].name,'min3178_technical')
            else:
                self.assertEqual(len(names),1); self.assertIsNone(ns['_min3313_chart_root'])
    def test_existing_paths_preserved(self):
        for token in ['show_summary=False, interactive=True','_stock_score_panel_below_chart(side=True)','render_context(st, _price_ctx, compact=True','st.plotly_chart(_fig,','DT.inject(code, tf)','_company_profile_below_chart()','_min3194_context.warning']:
            self.assertIn(token,self.source)
        self.assertEqual(self.source.count('key="min302_tf"'),1)
        self.assertEqual(self.source.count('anchor(st,"technical")'),1)
        self.assertEqual(self.source.count('position_text(_price_ctx, fresh=_fresh)'),1)

if __name__=='__main__': unittest.main()
