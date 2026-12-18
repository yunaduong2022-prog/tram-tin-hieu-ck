import ast,unittest
from pathlib import Path
from datetime import datetime, timedelta
from stock_news_v3184 import canonical_url,select_news,article_html,VN,rss_for_symbol
ROOT=Path(__file__).resolve().parents[1]
NOW=datetime(2026,12,18,16,0,tzinfo=VN)
def row(title='PHR tin',days=0,url='https://example.com/phr',**kw):
    return dict(title=title,link=url,date=NOW-timedelta(days=days),source='Nguồn',**kw)
class NavigationNews(unittest.TestCase):
    def test_periods_and_future(self):
        rows=[row(str(d),d,'https://example.com/'+str(d)) for d in (0,6,7,29,30,89,90,-1)]
        for days,n in [(7,2),(30,4),(90,6)]:self.assertEqual(len(select_news(rows,days,NOW)),n)
    def test_dedup(self):
        rows=[row(url='https://example.com/phr?utm_source=abc'),row(days=1),row('PHR khác',url='https://example.com/phr#section'),row('PHR tin',url='https://example.org/other')]
        self.assertEqual(len(select_news(rows,30,NOW)),1)
    def test_invalid_and_escaped(self):
        bad=[row(url='javascript:alert(1)'),dict(row(),date=None),dict(row(),date='bad'),row(url='https://u:p@site.test/')]
        self.assertFalse(select_news(bad,30,NOW));self.assertFalse(canonical_url('file:///a'))
        html=article_html(select_news([row('<script>bad</script>')],30,NOW)[0]);self.assertNotIn('<script>',html);self.assertIn('&lt;script&gt;',html)
    def test_symbol_match(self):
        # Stub provider validates that the filter is passed the selected symbol and name.
        class P:
            def codes_regex(self,codes):return codes
            def name_index(self,m,codes):return m
            def match_codes(self,item,rx,codes,names):return [c for c in codes if c in item['title'] or names[c]['Tên công ty'] in item['title']]
        rows=[row('PHR thông báo'),row('Cao su Phước Hòa dự án'),row('IDC báo cáo')]
        self.assertEqual(len(rss_for_symbol(rows,'PHR','Cao su Phước Hòa',P())),2)
        self.assertEqual(len(rss_for_symbol(rows,'IDC','IDICO',P())),1)
    def test_hooks(self):
        s=(ROOT/'app.py').read_text(encoding='utf-8-sig');t=ast.parse(s);page=next(n for n in t.body if isinstance(n,ast.FunctionDef) and n.name=='page_stock');hook=next(n for n in page.body if isinstance(n,ast.FunctionDef) and n.name=='_upcoming_events_below_chart');body=ast.get_source_segment(s,hook)
        self.assertLess(body.index('anchor(st,"events")'),body.index('_render_stock_news(st, code, _chart_name(code))'))
        self.assertIn('_render_events(code, hide_empty=False)',body);self.assertIn('nonlocal _events_done',body)
        self.assertEqual(sum(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='_upcoming_events_below_chart' for n in ast.walk(page)),1)
    def test_nav_component(self):
        tree=ast.parse((ROOT/'theme.py').read_text(encoding='utf-8-sig'));js=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_MIN283_JS' for t in n.targets))
        for token in ('data-min3184-active','aria-current','hashchange','clearInterval(timer)','min3177-valuation-panel','sample();','navScroll'):self.assertIn(token,js)
        self.assertNotIn("if (!light ||",js)
if __name__=='__main__':unittest.main()
