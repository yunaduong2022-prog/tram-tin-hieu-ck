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
    def test_actual_root_order_and_common_scope(self):
        # V3314 deliberately extends chart-first to all ticker and index views.
        body=self.page.body
        start=next(i for i,n in enumerate(body) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_min3313_chart_root' for t in n.targets))
        st=Fake(); ns={'st':st}
        exec(compile(ast.Module(body=body[start:start+2],type_ignores=[]),'<layout>','exec'),ns)
        self.assertEqual([c.name for c in st.root.children],['min3313_chart_first','min3313_quick_after_chart'])
        chart=next(n for n in body if isinstance(n,ast.With) and 'min3194_chart_workspace' in ast.unparse(n))
        self.assertIn('_min3313_chart_root',ast.unparse(chart.items[0].context_expr))
        self.assertIn('min3193_chart_toolbar',ast.unparse(chart))
        self.assertIn('min3194_plot',ast.unparse(chart))
        self.assertLess(self.source.index('key="min3194_plot"'),self.source.index('_min3193_alert = st.container'))
        self.assertIn('anchor(st,"technical")',self.source)
        self.assertIn('if _phr_unified(code) else None',self.source)
    def test_existing_paths_preserved(self):
        for token in ['show_summary=False, interactive=True','_stock_score_panel_below_chart(side=True)','render_context(st, _price_ctx, compact=True','st.plotly_chart(_fig,','DT.inject(code, tf)','_company_profile_below_chart()','_min3194_context.warning']:
            self.assertIn(token,self.source)
        self.assertEqual(self.source.count('key="min302_tf"'),1)
        self.assertEqual(self.source.count('anchor(st,"technical")'),1)
        calls = [n for n in ast.walk(self.page) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Name) and n.func.id == 'position_text']
        self.assertEqual(len(calls), 1)
        self.assertEqual(ast.unparse(calls[0]), 'position_text(_price_ctx, fresh=_display_fresh)')
        self.assertIn('_display_fresh = _fresh or bool(_historical_day)', self.source)
        self.assertIn('if not _fresh and data_mode == MODE_EOD else None', self.source)
        self.assertIn('EOD chưa xác nhận cập nhật; không phải tín hiệu hiện tại.', self.source)
        # V3321A22 removes only the duplicate standalone trading panel.
        self.assertNotIn('render_trading', self.source)
        views = [n for n in ast.walk(self.page) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Name) and n.func.id == 'render_views']
        self.assertEqual(len(views), 1)
        self.assertIn('_plan', ast.unparse(views[0]))
        self.assertIn('fresh=_display_fresh', ast.unparse(views[0]))
        self.assertIn('show_context=False', ast.unparse(views[0]))
        self.assertIn('render_context(st, _price_ctx', self.source)

if __name__=='__main__': unittest.main()
