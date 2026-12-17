import unittest
from pathlib import Path
from html.parser import HTMLParser
from contextlib import nullcontext
from tempfile import TemporaryDirectory
from stock_research_unified_v317 import enabled,header_metrics,load_parts,render,audit_rows,NAV,PEERS
from stock_navigation_v311 import nav

class Scan(HTMLParser):
    def __init__(self):super().__init__();self.ids=[];self.links=[];self.nav=0
    def handle_starttag(self,t,a):
        d=dict(a)
        if 'id' in d:self.ids.append(d['id'])
        if d.get('href','').startswith('#'):self.links.append(d['href'][1:])
        if t=='nav':self.nav+=1
class Fake:
    def __init__(self):self.parts=[];self.tables=[]
    def html(self,s):self.parts.append(s)
    def expander(self,*a,**k):return nullcontext()
    def caption(self,*a,**k):pass
    def warning(self,*a,**k):pass
    def markdown(self,*a,**k):pass
    def write(self,*a,**k):pass
    def subheader(self,*a,**k):pass
    def dataframe(self,rows,**kwargs):self.tables.append(rows)
class Unified(unittest.TestCase):
    def test_symbols_and_display_only(self):
        m=[{'label':'Giá','value':27.6},{'label':'P/E','value':8.44}]
        self.assertIs(header_metrics('IDC',m),m);self.assertEqual(len(header_metrics('PHR',m)),1);self.assertEqual(len(m),2)
        self.assertFalse(render(Fake(),'IDC',{},None,None,None,''))
    def test_snapshot_sections(self):
        _,parts,summary,source=load_parts();self.assertEqual(len(parts),7);self.assertNotIn('<nav',summary);self.assertIn('426,5',parts['earnings']);self.assertIn('469,9',parts['quality']);self.assertIn('46,1',parts['cash']);self.assertIn('WiData',source)
    def test_one_nav_all_anchors_and_single_flow(self):
        st=Fake();calls=[];nav(st,NAV)
        st.html('<span id="min311-chart"></span><span id="min311-technical"></span><span id="min311-events"></span>')
        with TemporaryDirectory() as root:
            self.assertTrue(render(st,'PHR',{}, {'P/E':'8.44'},27600,'2026-12-16','Legacy',flow=lambda:calls.append(1),root=Path(root)))
        scan=Scan();scan.feed(''.join(st.parts));self.assertEqual(scan.nav,1);self.assertEqual(len(scan.ids),len(set(scan.ids)));self.assertTrue(set(scan.links)<=set(scan.ids),set(scan.links)-set(scan.ids));self.assertEqual(calls,[1]);self.assertEqual(sum(x.startswith('phr-snapshot-min') for x in scan.ids),7)
    def test_audit_and_peers(self):
        x=audit_rows({'P/E':8.44});self.assertEqual(x[0]['WiData · 16/12/2026'],'6,11x');self.assertEqual(x[0]['MIN Trading · cơ sở hiện tại'],'8,44');self.assertEqual(x[-1]['MIN Trading · cơ sở hiện tại'],'—');self.assertNotIn('DRC',PEERS)
    def test_actual_app_route(self):
        s=(Path(__file__).resolve().parents[1]/'app.py').read_text(encoding='utf-8-sig');self.assertEqual(s.count('_render_phr_unified(st, code, WL.GROUPS'),1);self.assertIn('else:\n                _render_company(code, WL.GROUPS',s);self.assertEqual(s.count('_phr_header(code, _chart_metrics('),3);self.assertNotIn('_render_phr_snapshot(st, code,',s)
