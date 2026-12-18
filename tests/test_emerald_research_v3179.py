import unittest, re, ast, hashlib
from html.parser import HTMLParser
from pathlib import Path
from datetime import date
from emerald_research_v3179 import css,plan_html,summary_html,valuation_html,flow_title
from stock_research_unified_v3172 import load_parts
from stock_research_premium_v3172 import earnings_without_chart
from valuation_refinement_v3176 import render_html,load_snapshot
ROOT=Path(__file__).resolve().parents[1]
class Text(HTMLParser):
    def __init__(self):super().__init__();self.out=[];self.style=False
    def handle_starttag(self,t,a):
        if t=='style':self.style=True
    def handle_endtag(self,t):
        if t=='style':self.style=False
    def handle_data(self,d):
        if not self.style:self.out.append(d)
def text(s):
    p=Text();p.feed(s);return ''.join(p.out)
class Emerald(unittest.TestCase):
    def test_palettes_and_spacing(self):
        for dark,c in ((True,'#20594E'),(False,'#D5EDE3')):
            h=css(dark);self.assertIn(c,h);self.assertIn('margin-top:26px',h);self.assertIn('padding:9px 11px',h);self.assertIn('max-width:620px',h);self.assertNotIn('body{',h);self.assertNotIn('stMain',h);self.assertNotIn('plotly',h)
    def test_financial_plan_preserves_content(self):
        _,p,_,_=load_parts()
        for old in (p['earnings'],earnings_without_chart(p['earnings'])):
            new=plan_html(old);self.assertEqual(text(old),text(new));self.assertIn('min3179-revenue',new);self.assertIn('min3179-profit',new);self.assertIn('min3179-plan-source',new);self.assertEqual(re.findall(r'id="[^"]+"',old),re.findall(r'id="[^"]+"',new))
        self.assertEqual(plan_html('unrecognized markup'),'unrecognized markup')
    def test_summary_label_only(self):
        s='<h3>PHR · Tổng quan nghiên cứu V3.1.7.2</h3><a href="#min3177-valuation-panel">6,13x</a>'
        self.assertEqual(summary_html(s),s.replace('Tổng quan nghiên cứu V3.1.7.2','Tổng quan doanh nghiệp'))
    def test_valuation_presentation_and_scope(self):
        d=load_snapshot(ROOT/'data',date(2026,12,17))
        for dark in (True,False):
            for scope in ('peer','all'):
                for years in (1,3,5):
                    h=render_html('PHR',years,d,[],d['sector'],d['asof'],d['peers'],dark,scope)
                    for a in ('min3179-valuation','min3177-valuation-panel','e79-lower','e79-roe-up','6,13x','1,39x','4.519 đ','Chất lượng định giá',f'TB {years} năm'):self.assertIn(a,h)
        h=render_html('XYZ',3,{},[],'No data',None,[],True,'all');self.assertNotIn('min3179-valuation',h)
    def test_valuation_transform_does_not_change_text(self):
        old='<div class="vi3175"><div class="cmp"><span>TB ngành</span><span>10,23x · -40,1%</span></div><div class="cmp"><span>TB ngành</span><span>15,94% · +8,21 đpt</span></div></div>'
        for dark in (True,False):self.assertEqual(text(old),text(valuation_html(old,dark)))
    def test_integrations_and_engine(self):
        a=(ROOT/'app.py').read_text(encoding='utf-8-sig');n=next(n for n in ast.parse(a).body if isinstance(n,ast.FunctionDef) and n.name=='make_chart');self.assertEqual(hashlib.sha256(ast.get_source_segment(a,n).encode()).hexdigest(),'1c53ca5eceeebab38e8bcb246ed9196a863e8bc17938e549b1400383d05e87ab')
        u=(ROOT/'stock_research_unified_v3172.py').read_text(encoding='utf-8-sig');self.assertIn('plan_html(earnings_without_chart',u);self.assertIn('plan_html(earnings_chart',u);self.assertIn('st.html(flow_title(dark))',u);self.assertIn('emerald_css(dark)',u)
        e=(ROOT/'stock_events_v3055.py').read_text(encoding='utf-8-sig');self.assertIn('key="min3179_events") if R.symbol(code)=="PHR"',e)
        self.assertIn('Dòng tiền giao dịch',flow_title(True));self.assertIn('phr-snapshot-mincash:target',css(True))
if __name__=='__main__':unittest.main()
