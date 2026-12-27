import ast,sys,unittest
from pathlib import Path
from datetime import date
from decimal import Decimal as D
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from stock_research_hose_premium_v3318f3e2c import build_cards,summary_html,num
DAY=date(2026,12,27)

def fixture(symbol='HPG'):
    q=(2026,3);p=(2025,3)
    return {'revenue':{q:D('100'),p:D('70')},'parent_profit':{q:D('20'),p:D('10')},'gross_profit':{q:D('30')},'cfo':{p:D('90')},'assets':{q:D('200')},'equity':{q:D('80')}},{'symbol':symbol,'latest_public_date':'2026-10-29','release':'abcdef0123456789'}

def cards(finance=None,code='HPG',profile=None,sector=(),broker=None,risks=()):
    return build_cards(code,finance,profile or {},sector,broker or {},risks,DAY)

class Premium(unittest.TestCase):
    def test_eight_cards_and_no_backfill(self):
        c,period,stamp,release=cards(fixture());self.assertEqual(len(c),8);self.assertEqual(period,'Q3/2026');self.assertEqual(c[0][1],'20,0 tỷ');self.assertIn('+100,0%',c[0][2]);self.assertEqual(c[1][1],'30,0%');self.assertEqual(c[3][1],'—');self.assertEqual(c[7][1],'200,0 tỷ');self.assertNotIn('90,0',str(c))
    def test_missing_symbol_future_and_real_zero(self):
        for f in (None,fixture('FPT')):
            c,*_=cards(f);self.assertEqual(c[0][1],'—');self.assertEqual(c[3][1],'—')
        f=fixture();f[1]['latest_public_date']='2027-01-01';self.assertEqual(cards(f)[0][0][1],'—')
        f=fixture();f[0]['cfo'][(2026,3)]=D(0);self.assertEqual(cards(f)[0][3][1],'0,0 tỷ')
        for v in ('NaN','Infinity','bad',True,None):self.assertIsNone(num(v))
    def test_dates_and_broker(self):
        p={'valuation':{'P/E':6.3,'P/B':1.16},'valuation_date':'2026-12-01'}
        s=[{'value':3.7,'metric':'Sản lượng','period':'Q3/26','source':'Hòa Phát','published':'2026-10-29'}]
        c,*_=cards(fixture(),profile=p,sector=s,broker={'rows':[{'target_vnd':32700}]},risks=[('A','B')]);self.assertEqual(c[2][1],'3,70');self.assertEqual(c[4][1],'6,30x');self.assertEqual(c[5][1],'32.700 đ');self.assertEqual(c[6][1],'1 nhóm')
        p['valuation_date']='2027-01-01';self.assertEqual(cards(profile=p)[0][4][1],'—')
    def test_markup_themes_and_escape(self):
        c,p,s,r=cards(fixture())
        for dark in (True,False):
            h=summary_html('HPG','<script>',c,p,s,r,'<b>unsafe</b>',dark);self.assertEqual(h.count("class='min-e2c-card'"),8);self.assertIn('href=\'#min311-finance\'',h);self.assertNotIn('<script>',h);self.assertIn('&lt;b&gt;unsafe',h);self.assertIn('linear-gradient',h);self.assertIn('chưa đối chiếu',h)
    def test_guarded_integration(self):
        a=(ROOT/'app.py').read_text(encoding='utf-8-sig');b=(ROOT/'stock_onepage_v3060.py').read_text(encoding='utf-8-sig');ast.parse(a);ast.parse(b)
        self.assertIn('_hose_premium=_layout_pilot and code not in ("PHR", "IDC")',a);self.assertIn('if _hose_premium: _min3178_compact = True',a);self.assertEqual(a.count('premium_summary_slot=_hose_summary_slot'),1);self.assertIn('if premium_summary_slot is not None and _layout_pilot',b);self.assertIn('_render_hose_summary(st,code,_f3e1_data,p,groups,root,asof,price,day',b)
if __name__=='__main__':unittest.main()
