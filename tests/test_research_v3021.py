import ast, hashlib, sys, unittest
from pathlib import Path
from datetime import datetime
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import stock_compact_v3021 as C

class Compact321(unittest.TestCase):
    def test_fmt_and_missing(self):
        for v in (None,float('nan'),float('inf'),'bad'):
            self.assertEqual(C.fmt(v),'—')
        self.assertEqual(C.fmt(1234.5),'1.234,5')
        self.assertEqual(C.fmt(0),'0,0')
    def test_direction_short_history(self):
        self.assertEqual(C.direction({'enough':False,'dir':-1}),('Chưa đủ nến','gray'))
        self.assertEqual(C.direction({'enough':True,'dir':0}),('Ngang','amber'))
    def test_nearest_real_zones(self):
        zones=[dict(kind='Kháng cự',lo=26.4,hi=27.1),dict(kind='Hỗ trợ',lo=22.1,hi=22.9),dict(kind='Kháng cự',lo=23.6,hi=24.1),dict(kind='Hỗ trợ',lo=18,hi=19),dict(kind='Kháng cự',lo=20,hi=21),dict(kind='Hỗ trợ',lo=99,hi=100)]
        self.assertEqual(C.near_zones(zones,23.1),{'Hỗ trợ':(22.1,22.9),'Kháng cự':(23.6,24.1)})
        self.assertEqual(C.near_zones(zones,None),{})
        self.assertEqual(C.near_zones([dict(kind='Hỗ trợ',lo=23,hi=24)],23.1),{'Hỗ trợ':(23.,24.)})
    def test_forecast_no_fabricated_values(self):
        html=C.forecast_zones({'enough':False,'dir':-1,'fc':{'t1':20,'sl':24}},23.1,'Ngày')
        self.assertNotIn('Mục tiêu kịch bản 1',html);self.assertIn('Chưa đủ nến',html)
        html=C.forecast_zones({'enough':True,'dir':-1,'bias':-94,'fc':{'t1':21.2,'sl':24.1}},23.1,'Ngày')
        self.assertIn('21,2',html);self.assertIn('24,1',html);self.assertIn('không phải xác suất',html)
    def test_mtf_missing_and_escape(self):
        h=C.mtf_summary({'kind':'red','verdict':'<script>','score':-61,'text':'A & B'},{'D':{'enough':True,'dir':-1,'bias':-94,'partial':True}})
        self.assertEqual(h.count('id="mtf-conclusion"'),1);self.assertIn('&lt;script&gt;',h);self.assertNotIn('<script>',h);self.assertIn('Chưa đủ nến',h);self.assertIn('94/100',h)
    def test_backtest_tiles_no_trades(self):
        self.assertEqual(C.backtest_tiles(None),'')
        s=dict(n=22,win=50,pf=1.37,exp=.24,mdd=7.1,rec_n=7,rec_exp=.07)
        h=C.backtest_tiles(s)
        for v in ('22','50%','1,37','0,24R','7,1R','0,07R'):self.assertIn(v,h)
        self.assertEqual(C.pf_text(float('inf')),'∞')
        s.update(rec_n=0,rec_exp=float('nan'));self.assertNotIn('nan',C.backtest_tiles(s).lower())
    def test_summary_signal_with_current(self):
        a=dict(enough=True,dir=-1,wy={'kind':'acc'},pv_now={'side':1},pv_prev={'side':1,'date':datetime(2026,12,8)})
        h=C.overview(a,None,lambda w:'Tích lũy','GIẢM',40.37,'Ngày')
        self.assertIn('08/12/2026',h);self.assertIn('Tích lũy',h);self.assertIn('40,4',h)
        self.assertNotIn('Mua',C.overview({},None,lambda w:'x','—',None,'Ngày'))
    def test_chart_engine_functions_unchanged(self):
        source=(ROOT/'app.py').read_text(encoding='utf-8');tree=ast.parse(source)
        for name,expected in BASE_FN_HASHES.items():
            f=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name)
            self.assertEqual(hashlib.sha256(ast.get_source_segment(source,f).encode()).hexdigest(),expected,name)
    def test_score_computation_unchanged(self):
        source=(ROOT/'vip_score_bridge.py').read_text(encoding='utf-8');tree=ast.parse(source)
        for name,expected in SCORE_FN_HASHES.items():
            f=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name)
            body=ast.get_source_segment(source,f)
            if name=="render_vip_scores":
                # Only a read-only return of the already rendered result is added.
                self.assertTrue(body.endswith("\n    return display"));body=body.removesuffix("\n\n    return display")
            self.assertEqual(hashlib.sha256(body.encode()).hexdigest(),expected,name)
    def test_routes_and_scope(self):
        s=(ROOT/'app.py').read_text(encoding='utf-8');tree=ast.parse(s);f=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='page_stock');p=ast.get_source_segment(s,f)
        self.assertIn('_stock_score_panel_below_chart(side=True)',p);self.assertIn('stats=_bt_stats',p)
        self.assertEqual(p.count('E.backtest_stats(a["trades"], a["n"], include_short)'),1)
        self.assertIn('min302_technical_detail',p);self.assertIn('min302_workspace',p)
        self.assertIn('wyckoff-detail',p);self.assertIn('return page_stock_tab(sub)',s)
    def test_pure_rendering(self):
        a=dict(enough=True,dir=1,bias=33,zones=[],fc=None);b=a.copy();C.forecast_zones(a,23,'Ngày');self.assertEqual(a,b)
        self.assertNotIn('streamlit', (ROOT/'stock_compact_v3021.py').read_text())

BASE_FN_HASHES={'mtf_card': 'aaf5ea00fd6624d43aa1cd96496835fbbe15f9a39a652b40776be4c106315ac4', 'setup_card': '1ce23f9e248d45c9077d1304193ab6fedba988a19ad7b5ccf483d27945c7ae4d', 'zones_card': '70cd4adfcc64e5af43f66e3d2aa4620dedf38edfa694583f428163487f08e950', 'signals_card': 'fa22d4cb1559bf727f4cd13b198e263948a0f8479c1585ca09c3e0aa95f785b2', 'make_chart': '1c53ca5eceeebab38e8bcb246ed9196a863e8bc17938e549b1400383d05e87ab', 'range_bars': '25d6a18a7107b0d1053090856ada3b9039254105327c8dcc2b6bc77bec08df15', 'range_bar_ui': 'f88962b8713513c237a6ba44e3780ae0818269b6d3f875a08db1278903d52038', 'pick_layers': '7be256195d9516065d0003e479500177576fc5a1f04976c7172be2b7ed44cd9c', '_chart_metrics': 'a976108f61d655e02f4cedcec2d68955fe53abeee4f29a219f028dca6a6cfb10', 'page_stock_tab': '753b8fa40bc960f5e4b957cb3f0d9a9ba66303632f5283a4981d33c09a570c54'}

SCORE_FN_HASHES={'compute_vip_scores': 'acbc8dd1913f96434cf3e66f2bb9a8b0c83651370d8ac9151d94039f9da7ba1d', 'bank_shared_display': 'b770fc2894ef4fb69204ef1a0283a320979ca153b5e16a4b254b318cf0ea0e32', 'render_vip_scores': 'fed98da0d3963efd86646bc1b3eef3ad352b04463d9e9b8a9d630516f89488b2'}

if __name__=='__main__':unittest.main()
