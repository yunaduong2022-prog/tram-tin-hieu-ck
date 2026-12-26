import ast, unittest
from pathlib import Path
from types import SimpleNamespace
import market_flow_navigation_v3316 as M
ROOT=Path(__file__).resolve().parents[1]

class Fake:
    def __init__(self,state=None,click=False): self.session_state={} if state is None else state;self.click=click;self.captions=[]
    def radio(self,label,options,**kw): return self.session_state[kw['key']]
    def caption(self,text): self.captions.append(text)
    def button(self,*a,**kw): return self.click

class Routes(unittest.TestCase):
    def test_old_bookmark(self):
        s={'_nav_pending':(M.STOCK,'Dòng tiền'),'min3160_period':20,'selected_code':'PHR','min3160_source':'Cả hai','min3160_view':'Chi tiết cổ phiếu'}
        M.migrate_route(s);self.assertEqual(s['_nav_pending'],(M.MARKET,M.FOREIGN));self.assertTrue(s[M.OPEN]);self.assertEqual(s['min3160_period'],20);self.assertEqual(s['selected_code'],'PHR');self.assertEqual(s['min3160_source'],'Cả hai');self.assertEqual(s['min3160_view'],'Chi tiết cổ phiếu')
    def test_legacy_active(self):
        s={'nav_main':M.STOCK,'nav_sub':'Dòng tiền','_nav275_last_pages':{M.STOCK:'Dòng tiền',M.MARKET:M.PROP}}
        M.migrate_route(s);self.assertEqual(s['_nav_pending'],(M.MARKET,M.FOREIGN));self.assertEqual(s['_nav275_last_pages'],{M.STOCK:'Biểu đồ',M.MARKET:M.PROP})
    def test_explicit_pending_wins(self):
        s={'nav_main':M.STOCK,'nav_sub':'Dòng tiền','_nav_pending':(M.STOCK,'Biểu đồ')};M.migrate_route(s);self.assertNotIn(M.OPEN,s);self.assertEqual(s['_nav_pending'],(M.STOCK,'Biểu đồ'))
    def test_aliases(self):
        for src,rank in [('Khối ngoại','foreign'),('Tự doanh','proprietary')]:
            s={'_nav_pending':(M.STOCK,src)};M.migrate_route(s);self.assertEqual(s['min3160_rank_source'],rank);self.assertEqual(s['min3160_source'],src)
    def test_no_redirect_unrelated(self):
        for m,sub in [(M.STOCK,'Biểu đồ'),(M.STOCK,'Tin tức'),(M.MARKET,M.PROP),('Ngành','Dòng tiền')]:
            s={'nav_main':m,'nav_sub':sub};old=s.copy();M.migrate_route(s);self.assertEqual(s,old)
    def test_default_overview_only(self):
        st=Fake();calls=[];M.render_foreign_market(st,lambda:calls.append('overview'),lambda:calls.append('advanced'));self.assertEqual(calls,['overview'])
    def test_advanced_only(self):
        st=Fake({M.OPEN:True});calls=[];M.render_foreign_market(st,lambda:calls.append('overview'),lambda:calls.append('advanced'));self.assertEqual(calls,['advanced']);self.assertNotIn(M.OPEN,st.session_state);self.assertTrue(st.captions)
    def test_switch_back(self):
        st=Fake({M.MODE:M.OVERVIEW});self.assertEqual(M.render_foreign_market(st,lambda:'OV',lambda:'ADV'),'OV')
    def test_prop_link(self):
        st=Fake(click=True);calls=[];M.proprietary_rank_link(st,lambda *a:calls.append(a));self.assertEqual(calls,[(M.MARKET,M.FOREIGN)]);self.assertEqual(st.session_state['min3160_rank_source'],'proprietary');self.assertTrue(st.session_state[M.OPEN])
    def test_prop_no_click(self):
        st=Fake();M.proprietary_rank_link(st,lambda *a:self.fail('Unexpected navigation'));self.assertEqual(st.session_state,{})
    def test_menu_and_dispatch(self):
        n=(ROOT/'nav.py').read_text(encoding='utf-8-sig');a=(ROOT/'app.py').read_text(encoding='utf-8-sig');tree=ast.parse(n)
        menu=next(ast.literal_eval(x.value) for x in tree.body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='MENU' for t in x.targets))
        self.assertEqual(menu[M.STOCK],['Biểu đồ','Thống kê giao dịch','Tin tức']);self.assertIn(M.FOREIGN,menu[M.MARKET]);self.assertIn(M.PROP,menu[M.MARKET]);self.assertLess(n.index('migrate_route(st.session_state)'),n.index('pending = st.session_state.pop'))
        self.assertIn('render_foreign_market(st, FF.render, lambda: page_stock_group_v315("Dòng tiền"))',a);self.assertIn('return PMD.render_from_index()',a);self.assertIn('from stock_flow_ui_v3160 import render_flow',a);self.assertIn('flow=_flow',a);self.assertIn('return page_stock()',a);self.assertNotIn('sub in ("Thống kê giao dịch", "Dòng tiền", "Tin tức")',a)

if __name__=='__main__': unittest.main()
