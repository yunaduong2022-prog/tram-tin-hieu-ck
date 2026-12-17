import unittest
from pathlib import Path
from html.parser import HTMLParser
from stock_research_phr_pilot import render
class Scan(HTMLParser):
    def __init__(self):
        super().__init__(); self.ids=[]; self.links=[]; self.scripts=[]
    def handle_starttag(self, tag, attrs):
        d=dict(attrs)
        if 'id' in d:self.ids.append(d['id'])
        if d.get('href','').startswith('#'):self.links.append(d['href'][1:])
        if tag in ('script','iframe') or any(k.startswith('on') for k in d):self.scripts.append(tag)
class Fake:
    def __init__(self):self.parts=[]
    def html(self,html):self.parts.append(html)
class Pilot(unittest.TestCase):
    def test_no_other_symbols(self):
        st=Fake();self.assertFalse(render(st,'IDC','summary'));self.assertEqual(st.parts,[])
    def test_anchors_and_safe_html(self):
        st=Fake();self.assertTrue(render(st,'PHR','summary'));self.assertTrue(render(st,'PHR','detail'));p=Scan();p.feed(''.join(st.parts));self.assertEqual(len(p.ids),len(set(p.ids)));self.assertTrue(set(p.links)<=set(p.ids));self.assertFalse(p.scripts);self.assertEqual(sum(x.startswith('phr-snapshot-min') and x!='phr-snapshot-minfinancial' for x in p.ids),7);self.assertIn('426,5',st.parts[1]);self.assertIn('16/12/2026',st.parts[0]);self.assertIn('Doanh thu thuần',st.parts[1])
    def test_invalid_part(self):
        with self.assertRaises(ValueError):render(Fake(),'PHR','bad')
    def test_integration(self):
        app=(Path(__file__).resolve().parents[1]/'app.py').read_text(encoding='utf-8-sig');self.assertEqual(app.count('from stock_research_phr_pilot import render as _render_phr_snapshot'),1);self.assertEqual(app.count('_render_phr_snapshot(st, code, "summary")'),1);self.assertEqual(app.count('_render_phr_snapshot(st, code, "detail")'),1);self.assertLess(app.index('_render_phr_snapshot(st, code, "summary")'),app.index('_render_company(code, WL.GROUPS'));self.assertGreater(app.index('_render_phr_snapshot(st, code, "detail")'),app.index('_render_company(code, WL.GROUPS'))
if __name__=='__main__':unittest.main()
