import ast,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import stock_compact_v3021 as C
class Hotfix322(unittest.TestCase):
    def test_forecast_six_fields(self):
        a={'enough':True,'dir':-1,'bias':-94,'fc':{'lo':23.3,'hi':22.9,'t1':21.2,'t2':20.2,'sl':24.1},'zones':[{'kind':'Hỗ trợ','lo':22.1,'hi':22.9}]}
        h=C.forecast_zones(a,23.1,'Ngày')
        for v in ('21,2','20,2','22,9 – 23,3','24,1','Hỗ trợ','Kháng cự','repeat(2,minmax(0,1fr))'):self.assertIn(v,h)
        self.assertEqual(h.count('class="min321-tile"'),6)
    def test_missing_levels_stay_missing(self):
        h=C.forecast_zones({'enough':True,'fc':{'t1':1}},2,'Ngày')
        self.assertIn('—',h);self.assertNotIn('nan',h.lower())
        self.assertNotIn('Mục tiêu kịch bản 2',C.forecast_zones({'enough':False,'fc':{'t2':2}},2,'Ngày'))
    def test_header_escapes_and_preserves_ma(self):
        ma=' &nbsp; '.join(f'<b>MA{i}</b>' for i in range(7))
        h=C.chart_header('VRE','<name>',[{'label':'Giá','value':'23.10','px_chg':'+0,22%','sub':'test'},{'label':'P/E','value':'7,10'}],'<b>BRAND</b>','OHLC',ma)
        for v in ('&lt;name&gt;','23.10','7,10','OHLC','BRAND','+0,22%','test'):self.assertIn(v,h)
        for i in range(7):self.assertIn(f'MA{i}',h)
        self.assertNotIn('<name>',h)
    def test_score_html_route(self):
        s=(ROOT/'vip_score_bridge.py').read_text(); self.assertIn("if mode == 'stock_side':\n        st.html(_panel_html(display, mode=mode))",s)
        self.assertIn("st.markdown(_panel_html(display, mode=mode), unsafe_allow_html=True)",s)
    def test_overview_in_side_and_layout(self):
        s=(ROOT/'app.py').read_text(); f=next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name=='page_stock'); p=ast.get_source_segment(s,f)
        self.assertEqual(p.count('SC.overview('),1)
        self.assertIn('st.html(detail_html(SC.mtf_summary(',p);self.assertNotIn('col_main, col_side = st.columns([2.2, 1])',p)
        self.assertIn('st.html(SC.chart_header(',p);self.assertIn('SC.responsive_figure(_fig, _brand_tag())',p)
        self.assertIn('DT.inject(code, tf)',p);self.assertIn('_ma_row_html(code, localized=True)',p);self.assertNotIn('_ma_row_html(code) if MA_LAYER in layers',p)
    def test_ram_units(self):
        s=(ROOT/'app.py').read_text();self.assertIn('rss / 1048576:.0f} MiB',s);self.assertIn('V3.0.2.2 · RAM sau chuẩn bị dữ liệu',s)
        self.assertNotIn('rss / 1e6:.0f} MB',s)
if __name__=='__main__':unittest.main()
