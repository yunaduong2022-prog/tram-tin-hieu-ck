import ast, importlib.util, sys, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ma_horizon_v3202 import ma_note, collect_ma_notes, note_html
from stock_navigation_v311 import views_html, horizon_views

class HorizonMA(unittest.TestCase):
    def test_below(self):
        self.assertEqual(ma_note(27.05,'D',27.70,29.40),'P < MA20(D) 27.70 và MA50(D) 29.40')
    def test_above_mixed_equal(self):
        self.assertEqual(ma_note(33,'W',30.75,32.61),'P > MA20(W) 30.75 và MA50(W) 32.61')
        self.assertEqual(ma_note(30,'W',29,31),'P > MA20(W) 29.00, P < MA50(W) 31.00')
        self.assertEqual(ma_note(30,'M',31,29),'P < MA20(M) 31.00, P > MA50(M) 29.00')
        self.assertEqual(ma_note(30,'D',30,30),'P = MA20(D) 30.00 và MA50(D) 30.00')
        self.assertIn('P ≈ MA20(D) 30.00',ma_note(30.001,'D',30,31))
    def test_missing_stale(self):
        self.assertEqual(ma_note(30,'D',None,float('nan')),'Chưa đủ dữ liệu MA20/50(D)')
        self.assertEqual(ma_note(30,'D',None,31),'P < MA50(D) 31.00; MA20(D) chưa có dữ liệu')
        self.assertEqual(ma_note(30,'W',29,0),'P > MA20(W) 29.00; MA50(W) chưa có dữ liệu')
        self.assertEqual(ma_note(float('inf'),'M',1,2),'Chưa đủ dữ liệu giá')
        self.assertEqual(set(collect_ma_notes({},'PHR',27,fresh=False).values()),{'Giá/MA chưa cập nhật'})
    def test_inline_markup_and_status(self):
        f={k:dict(enough=True,dir=-1) for k in 'DWM'}; v=horizon_views(f,{})
        notes={n:ma_note(27.05,t,28,30) for n,t in zip(v,'DWM')}
        html=views_html(v,ma_notes=notes)
        for n, t in zip(v,'DWM'):
            self.assertIn(n.upper()+' <span class="min3202-ma-note"',html)
            self.assertIn(f'MA20({t})',html)
            self.assertIn(v[n][0],html)
        self.assertNotIn('class="min3202-ma-note"',views_html(v))
        self.assertIn('font-size:12px;font-weight:700',html)
        self.assertIn('&lt;script&gt;',note_html('<script>'))
        self.assertNotIn('<script>',note_html('<script>'))
    def test_symbol_markup_and_precision(self):
        self.assertEqual(ma_note(27.05,'D',27.72,29.39),'P < MA20(D) 27.72 và MA50(D) 29.39')
        self.assertEqual(ma_note(1000,'D',1234.56,1500),'P < MA20(D) 1234.56 và MA50(D) 1500.00')
        mixed=note_html(ma_note(30,'D',29,31))
        self.assertIn('P &gt;',mixed)
        self.assertIn('P &lt;',mixed)
        self.assertIn('var(--red,',mixed)
        self.assertIn('var(--green,',mixed)
        self.assertIn('font-size:12px',mixed)
        self.assertIn('font-weight:500',mixed)
        self.assertNotIn('P <',mixed)
        self.assertIn('P =',note_html(ma_note(30,'D',30,30)))
        self.assertIn('P ≈',note_html(ma_note(30.001,'D',30,31)))
        self.assertNotIn('var(--red,',note_html('Giá/MA chưa cập nhật'))
        self.assertIn('&lt;script&gt;',note_html('P < MA20(D) <script>'))
    def test_app_hook(self):
        s=(ROOT/'app.py').read_text(encoding='utf-8-sig'); tree=ast.parse(s,feature_version=(3,11))
        page=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='page_stock')
        body=ast.get_source_segment(s,page)
        self.assertEqual(body.count('collect_ma_notes(frames,code,info["Giá"],fresh=_display_fresh)'),1)
        self.assertIn('show_context=False,ma_notes=_ma_notes)',body)
    @unittest.skipUnless(importlib.util.find_spec('pandas'),'requires pandas')
    def test_raw_frames_and_month_gap(self):
        import pandas as pd
        def row(code,a,b):return {'Mã':code,'MA20':a,'MA50':b}
        month=pd.DataFrame([dict(row('PHR',31.8,28.25),Ngày=d) for d in pd.date_range('2022-11-01',periods=50,freq='MS')])
        f={'D':pd.DataFrame([row('PHR',27.72,29.39),row('AAA',100,100)]),'W':pd.DataFrame([row('PHR',30.75,32.61)]),'M':month}
        x=collect_ma_notes(f,'PHR',27.05)
        self.assertIn('27.72 và MA50(D) 29.39',x['Ngắn hạn']);self.assertIn('30.75',x['Trung hạn']);self.assertIn('31.80 và MA50(M) 28.25',x['Dài hạn'])
        f['M']=month.drop(index=2)
        self.assertIn('MA50(M) chưa có dữ liệu',collect_ma_notes(f,'PHR',27.05)['Dài hạn'])
        f['M']=month.drop(index=40)
        self.assertIn('Chưa đủ dữ liệu',collect_ma_notes(f,'PHR',27.05)['Dài hạn'])
        self.assertIn('Chưa đủ dữ liệu',collect_ma_notes(f,'XYZ',27.05)['Ngắn hạn'])

class TechnicalVisual3204(unittest.TestCase):
    def test_scoped_palettes_and_all_statuses(self):
        from technical_visual_v3204 import css
        from technical_research_v3178 import title_html
        for dark in (True,False):
            h=css(dark)
            self.assertIn('.st-key-min3178_technical',h)
            self.assertIn('min3191-price-grid',h)
            self.assertIn('mvs-side',h)
            self.assertIn(h,title_html(dark))
            for tone in ('red','green','amber','gray'):
                self.assertIn('data-tone="'+tone+'"',h)
        self.assertNotEqual(css(True),css(False))
        v={str(i):(tone,tone,'<detail>') for i,tone in enumerate(('red','green','amber','gray'))}
        h=views_html(v)
        for tone in ('red','green','amber','gray'):self.assertIn('data-tone="'+tone+'"',h)
        self.assertEqual(h.count('class="min311-status"'),4)
        self.assertIn('&lt;detail&gt;',h)
    def test_scenarios_preserve_content(self):
        from technical_visual_v3204 import scenarios_html
        from stock_trading_context_v3111 import context_scenarios
        from html import escape
        for status in ('near_support','near_resistance','middle','breakout','above_unconfirmed','retest','extended','breakdown'):
            c=dict(status=status,close=27.05,resistance=28.15,support=27.1,range_low=26.5,atr=1.,retest=27.2,near_resistance=False)
            rows=context_scenarios(c);h=scenarios_html(rows)
            for title,detail in rows:
                self.assertIn(escape(title),h);self.assertIn(escape(detail),h)
        self.assertNotIn('<script>',scenarios_html([('<script>','x'),('y','z')]))
    def test_score_note_preserves_missing_and_zero(self):
        from research_intelligence_v3199 import score_note
        for val,expected in ((None,'—'),(0,'0/100'),(25,'25/100')):
            h=score_note(dict(system=val,fa=78,ta=7))
            self.assertIn('Điểm hệ thống: '+expected,h)
            self.assertIn('FA cao · TA thấp',h)
            self.assertIn('FA và TA',h)
            self.assertIn('<details>',h)
        self.assertNotIn('FA cao · TA thấp',score_note(dict(system=25,fa=None,ta=7)))
        self.assertNotIn('FA cao · TA thấp',score_note(dict(system=25,fa=80,ta=80)))


class UnifiedVisual3205(unittest.TestCase):
    def test_unified_gradient_and_neutral_cards(self):
        from technical_visual_v3204 import css
        root='.st-key-min3178_technical'
        for dark in (True,False):
            h=css(dark)
            self.assertIn('--v3205-head:linear-gradient(',h)
            self.assertIn('--v3205-card:linear-gradient(',h)
            self.assertIn('--v3205-soft:linear-gradient(',h)
            self.assertIn(root+' h3.min3178-title',h)
            for selector in (' .min311-views .min311-view',' .min3191-price-grid .min3178-level'):
                rule=h.split(root+selector+'{',1)[1].split('}',1)[0]
                self.assertIn('background:var(--v3205-card)!important',rule)
                self.assertIn('box-shadow:none!important',rule)
            self.assertNotIn('box-shadow:inset',h)
            self.assertNotIn('redbg',h)
            self.assertNotIn('greenbg',h)
            self.assertNotIn('amberbg',h)
    def test_inline_ma_and_simple_score(self):
        from technical_visual_v3204 import css
        h=css(True)
        rule=h.split('.min311-view .min3202-ma-note{',1)[1].split('}',1)[0]
        self.assertIn('display:inline;',rule)
        self.assertIn('border:0!important',rule)
        self.assertIn('background:none!important',rule)
        rule=h.split('.mvs-side .mvs-item{',1)[1].split('}',1)[0]
        self.assertIn('border:0!important',rule)
        self.assertIn('background:transparent!important',rule)
    def test_scope_and_status_colors(self):
        import re
        from technical_visual_v3204 import css
        root='.st-key-min3178_technical'
        for dark in (True,False):
            h=css(dark)
            for selector in re.findall(r'(?:^|[}\n])([^{}]+)\{',h.removeprefix('<style>')):
                selector=selector.strip()
                if selector and not selector.startswith('@'):
                    self.assertTrue(selector.startswith(root),selector)
            for tone in ('red','green','amber','gray'):
                self.assertIn('data-tone="'+tone+'"]{--v3205-status:var(--v3205-'+tone+')}',h)


if __name__=='__main__':unittest.main()
