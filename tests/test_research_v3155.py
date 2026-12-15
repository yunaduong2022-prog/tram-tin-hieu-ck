import csv
import io
import json
from pathlib import Path
import unittest
from stock_presets_v3155 import DEFAULTS, PRESETS, PARAM, CODE_PARAM, preset, encode, decode, restore_once, route_query, filter_snapshot, audit_csv

class PresetTests(unittest.TestCase):
    def test_presets(self):
        for name,(cap,liq,metric) in PRESETS.items():
            p=preset(name)
            self.assertEqual((p['min3154_cap_mode'],p['min3153_liq'],p['min3152_sort_strength']),(cap,liq,metric))
            self.assertEqual(p['min315_scope'],'Toàn bộ mã');self.assertEqual(p['min315_stats_view'],'Biến động giá')
        p=preset('Cổ phiếu dẫn dắt'); self.assertEqual(p['min3154_cap_mode'],5000);self.assertEqual(p['min3153_liq'],20)
    def test_bookmark_roundtrip(self):
        state=dict(DEFAULTS,min315_industry='Ngân hàng',min3154_cap_mode='custom',min3154_cap_min=5000.5,min3154_cap_max=20000,min3155_exclude_snapshot=True,min3152_sort_strength='leader',secret='NEVER')
        token=encode(state); self.assertNotIn('secret',token);self.assertNotIn('NEVER',token)
        actual=decode(token); self.assertEqual(actual,{k:state[k] for k in DEFAULTS})
        target={};self.assertTrue(restore_once(target,token));target['min3153_liq']=50;self.assertFalse(restore_once(target,token));self.assertEqual(target['min3153_liq'],50)
        self.assertTrue(restore_once({},token))
    def test_invalid_tokens(self):
        for token in ('','{','[]','x'*3001,'null','1'):
            self.assertIsNone(decode(token))
        x=decode(json.dumps({'min3154_cap_min':10**600,'min3153_liq':True,'min3154_cap_mode':[],'min3155_exclude_snapshot':'true','min3152_sort_strength':{},'min315_industry':'bad\ntext'}))
        self.assertEqual(x,DEFAULTS)
        self.assertEqual(decode('{"min3154_cap_max":NaN}'),DEFAULTS)
    def test_route(self):
        st={};p={PARAM:encode(preset('Cổ phiếu dẫn dắt'))};route_query(st,p,{'IDC'})
        self.assertEqual(st.pop('_nav_pending'),('Cổ phiếu','Thống kê giao dịch')); self.assertEqual(st['min3153_liq'],20)
        route_query(st,p,{'IDC'});self.assertNotIn('_nav_pending',st)
        p[CODE_PARAM]='idc';route_query(st,p,{'IDC'});self.assertEqual(st['selected_code'],'IDC');self.assertEqual(st.pop('_nav_pending'),('Cổ phiếu','Biểu đồ'));self.assertNotIn(CODE_PARAM,p)
        p[CODE_PARAM]='BAD';route_query(st,p,{'IDC'});self.assertNotIn('_nav_pending',st);self.assertEqual(st['selected_code'],'IDC')
        st={};p={CODE_PARAM:'IDC',PARAM:encode(preset('Cổ phiếu dẫn dắt'))};route_query(st,p,{'IDC'});self.assertEqual(st['_nav_pending'],('Cổ phiếu','Biểu đồ'))
    def test_snapshot_filter(self):
        rows=[{'Mã':'A','Loại vốn hóa':'snapshot'},{'Mã':'B','Loại vốn hóa':'estimate'},{'Mã':'C','Loại vốn hóa':'missing'}]
        self.assertEqual(filter_snapshot(rows,False),rows);self.assertEqual([r['Mã'] for r in filter_snapshot(rows,True)],['B','C'])
    def test_audit_not_guess(self):
        rows=[{'Mã':'AAA','Tên doanh nghiệp':'=cmd','Ngành':'Chưa phân loại','Sàn':'Chưa phân loại','Vốn hóa (tỷ)':None}, {'Mã':'BBB','Ngành':'A','Sàn':'HOSE','Nguồn sàn':'SSI_PRICE_LIMITS_HISTORICAL','Vốn hóa (tỷ)':5000,'Loại vốn hóa':'snapshot'}]
        result=list(csv.DictReader(io.StringIO(audit_csv(rows).decode('utf-8-sig'))));self.assertEqual(result[0]['Tên doanh nghiệp'],"'=cmd");self.assertEqual(result[0]['Vốn hóa (tỷ)'],'');self.assertIn('Thiếu vốn hóa',result[0]['Cần rà soát']);self.assertIn('Thiếu ngành',result[0]['Cần rà soát']);self.assertIn('Sàn lịch sử',result[1]['Cần rà soát']);self.assertIn('Vốn hóa snapshot',result[1]['Cần rà soát']);self.assertEqual(result[1]['Vốn hóa (tỷ)'],'5000')
    def test_integration(self):
        root=Path(__file__).resolve().parents[1]
        app=(root/'app.py').read_text(encoding='utf-8-sig'); self.assertLess(app.index('_route_stock_bookmark(st.session_state'),app.index('main, sub = NAV.render_nav()'))
        menu=(root/'stock_menu_v315.py').read_text(encoding='utf-8-sig');self.assertIn('audit_csv(rows)',menu);self.assertIn('filtered = filter_snapshot(filtered, exclude_snapshot)',menu);self.assertIn("on_click=apply_preset",menu)
        table=(root/'stock_tabs.py').read_text(encoding='utf-8-sig');self.assertIn("?min3155_code=",table);self.assertIn('research_links=ranked',table);self.assertIn("a.rel='noopener noreferrer'",table)
