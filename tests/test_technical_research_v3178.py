import ast, unittest, sys
from pathlib import Path
from contextlib import nullcontext
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from technical_research_v3178 import title_html, levels_html, compact_css, TITLE
from stock_trading_context_v3111 import render_context

class Fake:
    def __init__(self): self.log=[]
    def __getattr__(self,name):
        def call(*a,**k):
            self.log.append((name,a,k))
            if name=='columns':return [nullcontext() for _ in range(a[0])]
            if name=='expander':return nullcontext()
        return call

class Technical3178(unittest.TestCase):
    def test_title_and_palette(self):
        for dark in (True,False):
            h=title_html(dark);self.assertIn(TITLE,h);self.assertIn('gap:8px',h);self.assertIn('st-key-min3178_technical',h)
            self.assertNotIn('stMain',h);self.assertNotIn('plotly',h)
        self.assertNotEqual(compact_css(True),compact_css(False))
    def test_levels_escape(self):
        h=levels_html([('A','28,15'),('B','27,10'),('C','<x>')]);self.assertIn('28,15',h);self.assertIn('27,10',h);self.assertIn('&lt;x&gt;',h);self.assertNotIn('<x>',h)
        for k in ('resistance','support','low'):self.assertIn('min3178-'+k,h)
    def test_context_same_content_and_warnings(self):
        for status in ('middle','near_resistance','breakdown','retest'):
            ctx=dict(status=status,close=27.7,resistance=28.15,support=27.1,range_low=26.5,atr=1.,retest=27.2,near_resistance=False)
            a,b=Fake(),Fake();render_context(a,ctx);render_context(b,ctx,compact=True)
            self.assertEqual([x for x in a.log if x[0]!='html'],[x for x in b.log if x[0]!='html'])
            h=next(x[1][0] for x in b.log if x[0]=='html');self.assertIn('min3178-levels',h)
            for val in ('28,15','27,10','26,50'):self.assertIn(val,h)
    def test_current_quote(self):
        for dark in (False,True):
            for color in ('#CF2030','#008653','#95600F','#A33DDB','#1596B7'):
                ctx=dict(status='near_support',close=27.35,resistance=28.15,support=27.4,range_low=26.5,atr=1.,retest=None,near_resistance=False)
                for compact in (True,False):
                    st=Fake();render_context(st,ctx,compact=compact,quote=('PHR',27.35,{'px_color':color,'px_chg':'-0,80 (-2,84%)'},dark))
                    h=next(x[1][0] for x in st.log if x[0]=='html')
                    self.assertIn('PHR | 27,35',h);self.assertIn('Giá hiện tại',h);self.assertIn('style="color:'+color+'"',h);self.assertIn('-0,80 (-2,84%)',h)
                    self.assertEqual(h.count('<div class="min3178-level'),5)
                    self.assertLess(h.index('PHR | 27,35'),h.index('Kháng cự tham chiếu'))
            h=levels_html([('A',1),('B',2),('C',3)],current=('HPG',25.4,26.0,{'px_color':'#CF2030','px_chg':'wrong'},dark))
            self.assertIn('HPG | 25,40',h);self.assertIn('Giá đóng cửa Ngày',h);self.assertNotIn('wrong',h)
            h=levels_html([('A',1),('B',2),('C',3)],current=('<X>',None,None,{},dark))
            self.assertIn('&lt;X&gt; | —',h);self.assertNotIn('<X>',h)
    def test_scope_and_order(self):
        s=(ROOT/'app.py').read_text(encoding='utf-8-sig');p=next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name=='page_stock');s=ast.get_source_segment(s,p)
        self.assertIn('_min3178_compact = code == "PHR"',s)
        self.assertIn('st.container() if not _min3178_compact else st.container(key="min3178_technical")',s)
        self.assertLess(s.index('st.html(title_html(TH.is_dark()))'),s.index('if _min3178_compact: st.caption(_min3178_price_note)'))
        # The summary_slot is allocated before controls, then populated later.
        # Assert the UI anchor precedes the indicator controls while the summary
        # price note is still rendered before the existing alert banner.
        anchor = 'anchor(st,"technical")'
        self.assertEqual(s.count(anchor), 1)
        self.assertLess(s.index('summary_slot = st.container()'), s.index(anchor))
        self.assertLess(s.index(anchor), s.index('_preset_cols=st.columns(3)'))
        self.assertLess(s.index('_preset_cols=st.columns(3)'), s.index('alert_banner(a, tf)'))
        self.assertLess(s.index('if _min3178_compact: st.caption(_min3178_price_note)'), s.index('alert_banner(a, tf)'))
        self.assertIn('else: render_context(st, _price_ctx, quote=_min3191_quote)',s)
        self.assertIn('_stock_score_panel_below_chart(side=True)',s)

if __name__=='__main__':unittest.main()
