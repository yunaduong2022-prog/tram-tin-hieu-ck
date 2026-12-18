import unittest,re,ast,hashlib
from html.parser import HTMLParser
from pathlib import Path
from datetime import date
from compact_research_v3177 import CSS,VALUATION_CSS,business_html,summary_html,annual_chart_html
from valuation_intelligence_v3175 import load_snapshot
from valuation_refinement_v3176 import render_html,render
from stock_research_unified_v3172 import load_parts,project_tracker
ROOT=Path(__file__).resolve().parents[1]
class Text(HTMLParser):
    def __init__(self):super().__init__();self.data=[]
    def handle_data(self,s):self.data.append(s)
def text(s):
    p=Text();p.feed(s);return ''.join(p.data)
class Compact(unittest.TestCase):
    def setUp(self):self.d=load_snapshot(ROOT/'data',date(2026,12,17))
    def test_business_preserves_all_text_and_links(self):
        _,p,_,_=load_parts();old=project_tracker(p['business']);new=business_html(old)
        self.assertEqual(text(old),text(new));self.assertEqual(re.findall(r'href="[^"]+"',old),re.findall(r'href="[^"]+"',new));self.assertIn('land-split',new);self.assertIn('biz-risk',new)
    def test_overview_snapshot(self):
        _,_,s,_=load_parts();h=summary_html(s,self.d)
        for val in ('6,13x','1,39x','6.756 tỷ','17/12/2026','16/12','#min3177-valuation-panel'):self.assertIn(val,h)
        self.assertNotIn('6,11x',h);self.assertNotIn('6.732 tỷ',h);self.assertEqual(summary_html(s,{}),s.replace('href="#phr-snapshot-minvalue"','href="#min3177-valuation-panel"'))
    def test_valuation_shortcut_targets_real_heading(self):
        _,_,s,_=load_parts()
        for data in (self.d,{}):
            for dark in (True,False):
                h=summary_html(s,data)
                panel=render_html('PHR',3,data,[],data.get('sector','Archive'),data.get('asof'),data.get('peers',[]),dark,'all')
                self.assertEqual(h.count('href="#min3177-valuation-panel"'),2)
                self.assertNotIn('href="#phr-snapshot-minvalue"',h)
                self.assertEqual(panel.count('id="min3177-valuation-panel"'),1)
                self.assertRegex(panel,r'<h3 id="min3177-valuation-panel"[^>]*>03 · Định giá[^<]+</h3>')
    def test_chart_is_html_not_svg(self):
        for dark in (True,False):
            h=annual_chart_html(self.d['annual']['PHR'][-7:],dark)
            self.assertEqual(h.count('class="v77-bar"'),14);self.assertIn('38,1%',h);self.assertIn('2025',h);self.assertNotIn('<svg',h)
        h=annual_chart_html([{'year':2024,'roe':-.1,'roa':None},{'year':2025,'roe':0,'roa':.2}],True)
        self.assertEqual(h.count('class="v77-bar"'),3);self.assertIn('-10,0%',h);self.assertIn('0,0%',h)
        self.assertIn('Chưa có dữ liệu',annual_chart_html([],True))
    def test_render_all_scopes_and_periods(self):
        for dark in (True,False):
            for y in (1,3,5):
                for scope,n in (('peer','6/6'),('all','16/17')):
                    h=render_html('PHR',y,self.d,[],self.d['sector'],self.d['asof'],self.d['peers'],dark,scope)
                    for val in (n,'Định giá &amp; hiệu quả sinh lời · PHR</h3>','class="v77-bar"','Trung vị ngành',f'TB {y} năm','align-items:start'):self.assertIn(val,h)
                    self.assertNotIn('<svg',h)
    def test_native_controls_same_row(self):
        class Column:
            def __init__(self,st):self.st=st
            def radio(self,label,options,**kw):self.st.labels.append(label);return options[kw['index']]
        class Fake:
            def __init__(self):self.labels=[];self.count=0
            def columns(self,n):self.count=n;return [Column(self),Column(self)]
            def html(self,h):self.h=h
            def caption(self,h):pass
        s=Fake();render(s,'PHR',{},ROOT/'data','2026-12-17',True,True);self.assertEqual(s.count,2);self.assertEqual(len(s.labels),2);self.assertIn('6/6',s.h)
    def test_scope_and_protected_engine(self):
        self.assertNotIn('body{',CSS);self.assertNotIn('stMain',CSS);self.assertNotIn('body{',VALUATION_CSS)
        a=(ROOT/'app.py').read_text(encoding='utf-8-sig');n=next(n for n in ast.parse(a).body if isinstance(n,ast.FunctionDef) and n.name=='make_chart');self.assertEqual(hashlib.sha256(ast.get_source_segment(a,n).encode()).hexdigest(),'1c53ca5eceeebab38e8bcb246ed9196a863e8bc17938e549b1400383d05e87ab')
if __name__=='__main__':unittest.main()
