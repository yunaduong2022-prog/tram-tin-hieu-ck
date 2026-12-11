import ast,sys,unittest
from pathlib import Path
from datetime import date
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import stock_research_dashboard_v3064 as D
from stock_official_v3067 import profile
from test_research_v3065 import Recorder

class SimplifiedResearch(unittest.TestCase):
    def test_note_once_and_no_extract_sections(self):
        st=Recorder(); note='IDC có hơn 7.000 tỷ đồng tiền mặt. Kỳ vọng quý I/2027.'
        with patch.object(D,'archive_notes',return_value=[]):D.render_thesis(st,'IDC',dict(thesis=note,risks='Thuế quan.'),ROOT/'data',date(2026,12,11))
        content='\n'.join(str(a[0]) for n,a,k in st.calls if a)
        self.assertEqual(sum(n=='markdown' and a[0].replace('**','')==note for n,a,k in st.calls),1)
        for label in ('LUẬN ĐIỂM TRỌNG TÂM','ĐỘNG LỰC TĂNG TRƯỞNG','Chi tiết số liệu','Triển vọng & các mốc theo dõi'):self.assertNotIn(label,content)
        self.assertIn('RỦI RO ĐẦU TƯ',content)
    def test_official_profile_dated(self):
        self.assertIsNone(profile('IDC',ROOT/'data',date(2026,11,10)))
        item=profile('IDC',ROOT/'data',date(2026,12,11));self.assertIn('2027–2030',item['text']);self.assertIn('dự kiến',item['text']);self.assertEqual(item['source'],'IDICO')
        self.assertIsNone(profile('ZZZZ',ROOT/'data',date(2026,12,11)))
    def test_sector_actual_not_plan(self):
        rows=D.sector_rows('IDC',ROOT/'data',date(2026,12,11),'kcn');item=next(r for r in rows if r['metric']=='Doanh thu chưa thực hiện (tỷ)');self.assertEqual(item['value'],5593);self.assertIn('xấp xỉ',item['period'])
    def test_chart_configuration(self):
        tree=ast.parse((ROOT/'app.py').read_text(encoding='utf8'));ns={}
        for name in ('desktop_chart_opts','mobile_chart_opts'):
            fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name);exec(compile(ast.Module(body=[fn],type_ignores=[]),'app.py','exec'),ns)
        self.assertTrue(ns['desktop_chart_opts']()['scrollZoom']);self.assertFalse(ns['mobile_chart_opts']('Cuộn trang')[1]['scrollZoom'])
        self.assertTrue(ns['mobile_chart_opts']('Kéo & zoom')[1]['scrollZoom'])
        src=(ROOT/'app.py').read_text(encoding='utf8');self.assertIn('shared_xaxes=True',src)
        defaults=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='LAYER_DEFAULT' for t in n.targets))
        vals=[n.value for n in defaults.value.elts if isinstance(n,ast.Constant)]
        for v in ('Dual Ichimoku','Khối lượng','VNINDEX','RS vs VNINDEX','MACD','RSI','StochRSI'):self.assertIn(v,vals)
        page=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='page_stock');self.assertGreaterEqual(sum(isinstance(n,ast.Call) and ast.unparse(n.func)=='desktop_chart_opts' for n in ast.walk(page)),3)
if __name__=='__main__':unittest.main()
