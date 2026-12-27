import ast,unittest,tempfile,json,sys
from pathlib import Path
from datetime import date
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import company_profile_v3318f3e2d as M
DAY=date(2026,12,27)

def section(**kwargs):
    return dict(verified=True,as_of='2026-09-30',published='2026-10-31',source='Fixture only',url='https://example.invalid/report',**kwargs)

class Profile(unittest.TestCase):
    def test_menu(self):
        base=[('technical','Kỹ thuật'),('chart','Tổng quan'),('overview','Kinh doanh')]
        self.assertEqual([k for k,_ in M.menu(base)],['technical','chart','company-profile','overview']);self.assertEqual(M.menu(M.menu(base)),M.menu(base));self.assertEqual(M.menu(base[:1]),base[:1])
    def test_snapshot_scope_dates_and_approval(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'company_profile_v3318f3e2d';p.mkdir();f=p/'HPG.json'
            s=section(rows=[dict(name='Fixture',pct=0,shares=0)])
            for raw,ok in [(dict(symbol='HPG',shareholders=s),True),(dict(symbol='FPT',shareholders=s),False),(dict(symbol='HPG',shareholders=dict(s,verified=False)),False),(dict(symbol='HPG',shareholders=dict(s,published='2027-01-01')),False),(dict(symbol='HPG',shareholders=dict(s,url='javascript:bad')),False),(dict(symbol='HPG',shareholders=dict(s,published='2026-01-01')),False)]:
                f.write_text(json.dumps(raw));self.assertEqual(bool(M.load_snapshot(d,'HPG',DAY)),ok)
            self.assertEqual(M.load_snapshot(d,'FPT',DAY),{});self.assertEqual(M.load_snapshot(d,'../HPG',DAY),{})
    def test_ownership_missing_mixed_and_zero(self):
        s=section(rows=[dict(name='A',pct=30,shares=0),dict(name='B',pct=0)])
        r=M.shareholder_rows(s,DAY);self.assertEqual(r[0]['shares'],0);self.assertIsNone(r[1]['shares']);self.assertEqual(M.ownership_chart(r,s['as_of']),[('A',30),('B',0),('Phần còn lại',70)])
        for rows in [[dict(name='A',pct=70),dict(name='B',pct=40)],[dict(name='A',pct=20),dict(name='B',pct=20,as_of='2026-06-30')],[dict(name='A',pct=20),dict(name='B')],[dict(name='A',pct=20),dict(name='a',pct=20)]]:
            self.assertEqual(M.ownership_chart(M.shareholder_rows(section(rows=rows),DAY),s['as_of']),[])
        for x in (True,'NaN','Infinity',-1,101,None):self.assertIsNone(M.numeric(x,100))
    def test_groups(self):
        self.assertEqual(M.group_chart(section(values=dict(domestic_nonstate=80,foreign=20,state=0)),DAY),[('Trong nước ngoài Nhà nước',80),('Nước ngoài',20),('Nhà nước',0)])
        self.assertEqual(M.group_chart(section(values=dict(domestic_nonstate=80,foreign=20,state=1)),DAY),[])
        self.assertEqual(M.group_chart(section(values=dict(domestic_nonstate=80,foreign=20)),DAY),[])
    def test_app_contract(self):
        a=(ROOT/'app.py').read_text(encoding='utf-8-sig');p=next(n for n in ast.parse(a).body if isinstance(n,ast.FunctionDef) and n.name=='page_stock');s=ast.get_source_segment(a,p)
        self.assertLess(s.index('key="min3313_chart_first"'),s.index('key="min3313_quick_after_chart"'))
        self.assertLess(s.index('summary_slot = st.container()'),s.index('_phr_top=st.empty()'));self.assertLess(s.index('summary_slot = st.container()'),s.index('_hose_summary_slot=st.empty()'))
        self.assertEqual(s.count('_render_company_profile(st,code,dark=TH.is_dark())'),1);self.assertLess(s.index('_render_company_profile(st,code,dark=TH.is_dark())'),s.index('_render_phr_unified(st, code'))
        self.assertIn('premium_summary_slot=_hose_summary_slot, separate_profile=_separate_profile',s);self.assertIn('_overview_header.html(SC.chart_header',s)
        self.assertEqual(s.count('anchor(st,"technical")'),1)
        b=(ROOT/'stock_onepage_v3060.py').read_text(encoding='utf-8-sig');self.assertIn('if details and not separate_profile:',b)
        f=(ROOT/'stock_flat_navigation_v33162.py').read_text(encoding='utf-8-sig');self.assertIn("'company-profile'",f);self.assertIn('items=profile_menu(items)',f)
if __name__=='__main__':unittest.main()
