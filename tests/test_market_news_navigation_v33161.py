import ast, unittest, tempfile
from datetime import datetime, date, timedelta
from pathlib import Path
import market_news_navigation_v33161 as M
from stock_news_v3184 import VN
ROOT=Path(__file__).resolve().parents[1]
NOW=datetime(2026,12,26,10,0,tzinfo=VN)
def item(title,link='https://example.com/a',days=0,**kwargs):return dict(title=title,link=link,date=NOW-timedelta(days=days),source='Nguồn',**kwargs)

class News(unittest.TestCase):
    def test_pending(self):
        for old in M.OLD:
            s={'_nav_pending':('Cổ phiếu',old),'selected_code':'PHR'};M.migrate_route(s);self.assertEqual(s['_nav_pending'],('Tin tức','Doanh nghiệp'));self.assertEqual(s['selected_code'],'PHR')
    def test_active(self):
        s={'nav_main':'Cổ phiếu','nav_sub':'Tin tức','_nav275_last_pages':{'Cổ phiếu':'Tin tức','Ngành':'Tổng quan ngành'}};M.migrate_route(s);self.assertEqual(s['_nav_pending'],('Tin tức','Doanh nghiệp'));self.assertEqual(s['_nav275_last_pages'],{'Cổ phiếu':'Biểu đồ','Ngành':'Tổng quan ngành'})
    def test_pending_wins(self):
        s={'nav_main':'Cổ phiếu','nav_sub':'Tin tức','_nav_pending':('Cổ phiếu','Biểu đồ')};old=s.copy();M.migrate_route(s);self.assertEqual(s,old)
    def test_other_routes(self):
        for main,sub in [('Cổ phiếu','Biểu đồ'),('Thị trường','Dòng tiền khối ngoại'),('Tin tức','Điểm tin')]:
            s={'nav_main':main,'nav_sub':sub};old=s.copy();M.migrate_route(s);self.assertEqual(s,old)
    def test_filters(self):
        rows=[item('Lãi suất và tỷ giá'),item('VN-Index hồi phục','https://example.com/b'),item('Thông báo mới','https://example.com/c')]
        self.assertEqual(len(M.rss_rows(rows,M.TABS[0],7,NOW)),3)
        self.assertEqual([r['title'] for r in M.rss_rows(rows,M.TABS[1],7,NOW)],['Lãi suất và tỷ giá'])
        self.assertEqual([r['title'] for r in M.rss_rows(rows,M.TABS[2],7,NOW)],['VN-Index hồi phục'])
        self.assertEqual(len(M.rss_rows(rows,M.TABS[0],7,NOW,'lai suat')),1)
    def test_dedup_dates_and_invalid_links(self):
        rows=[item('A'),item('A','https://example.com/a?utm_source=x'),item('B','javascript:bad'),item('C','https://example.com/c',-1),item('D','https://example.com/d',8)]
        self.assertEqual(len(M.rss_rows(rows,M.TABS[0],7,NOW)),1)
    def test_calendar_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            for d in ['stock_events','stock_events_auto']:(p/d).mkdir()
            for d,s in [('stock_events','PHR'),('stock_events_auto','PHR'),('stock_events_auto','HPG'),('stock_events_auto','BAD')]: (p/d/(s+'.json')).write_text('{}')
            calls=[]
            def loader(code,**kwargs):
                calls.append(code)
                if code=='BAD':raise ValueError('bad schema')
                return [{'start':date(2026,12,28),'title':code,'status':'confirmed'}]
            rows,n,errors=M.event_rows(p,loader,NOW.date(),30)
            self.assertEqual(n,3);self.assertEqual(errors,['BAD']);self.assertEqual(calls,['BAD','HPG','PHR']);self.assertEqual([r['symbol'] for r in rows],['HPG','PHR'])
            rows,n,errors=M.event_rows(p,loader,NOW.date(),30,'PHR');self.assertEqual(n,1);self.assertEqual(len(rows),1)
    def test_menu(self):
        n=(ROOT/'nav.py').read_text(encoding='utf-8-sig');tree=ast.parse(n)
        menu=next(ast.literal_eval(x.value) for x in tree.body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='MENU' for t in x.targets))
        self.assertEqual(menu['Cổ phiếu'],['Biểu đồ','Thống kê giao dịch']);self.assertEqual(menu['Tin tức'],list(M.TABS));self.assertEqual(list(menu).index('Tin tức'),list(menu).index('Cổ phiếu')+1)
        self.assertLess(n.index('migrate_news_route(st.session_state)'),n.index('pending = st.session_state.pop'))
    def test_routes_preserved(self):
        a=(ROOT/'app.py').read_text(encoding='utf-8-sig');self.assertIn('return render_market_news(st, sub, lambda: page_stock_group_v315("Tin tức")',a);self.assertIn('return page_stock()',a);self.assertIn('_render_stock_news(st, code, _chart_name(code))',a);self.assertIn('_render_events(code, hide_empty=False)',a);self.assertIn('render_foreign_market(st, FF.render',a);self.assertNotIn('sub in ("Thống kê giao dịch", "Tin tức")',a)

if __name__=='__main__':unittest.main()
