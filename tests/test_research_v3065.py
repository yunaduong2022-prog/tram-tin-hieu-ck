"""One page layout guard; presentation changes must not reintroduce research tabs."""
import ast,sys,unittest
from pathlib import Path
from datetime import date
from unittest.mock import patch
from contextlib import nullcontext
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from stock_research_dashboard_v3064 import render_thesis

class Recorder:
    def __init__(self): self.calls=[]
    def __getattr__(self,name):
        def f(*a,**k):
            self.calls.append((name,a,k))
            if name=='columns':return [nullcontext() for _ in range(a[0] if isinstance(a[0],int) else len(a[0]))]
            return nullcontext()
        return f

class OnePageLayout(unittest.TestCase):
    def test_sections_direct_and_ordered(self):
        tree=ast.parse((ROOT/'stock_onepage_v3060.py').read_text())
        fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='render')
        headings=[n.value.args[0].value for n in sorted(ast.walk(fn),key=lambda n:getattr(n,"lineno",0)) if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and ast.unparse(n.value.func)=='st.subheader']
        self.assertEqual(headings,['01 · Tổng quan doanh nghiệp','02 · Kết quả kinh doanh & sức khỏe tài chính','03 · Luận điểm đầu tư','04 · Định giá & so sánh cùng ngành','05 · Dòng tiền','06 · Sự kiện doanh nghiệp'])
        self.assertFalse(any(isinstance(n,ast.Call) and ast.unparse(n.func)=='st.tabs' for n in ast.walk(fn)))
        calls=[ast.unparse(n) for n in ast.walk(fn) if isinstance(n,ast.Call)]
        for name in ('show_quarters','render_thesis','show_valuations','render_sector_facts','render_peers','download_research','flow','events'):
            self.assertTrue(any(x.startswith(name+'(') for x in calls),name)
    def test_author_note_directly_visible(self):
        st=Recorder();thesis='**Tài chính**\n\nTiền mặt hơn 7.000 tỷ đồng. Lợi nhuận giảm nhẹ. Kỳ vọng từ quý I/2027.';risks='Rủi ro thuế quan.'
        with patch('stock_research_dashboard_v3064.archive_notes',return_value=[]):
            render_thesis(st,'IDC',dict(thesis=thesis,risks=risks,updated='2026-12-10',sources='Nguồn A'),ROOT/'data',date(2026,12,10),{'parent_profit_vnd':-41.5})
        self.assertTrue(any(n=='markdown' and a[0].replace("**", "")==thesis.replace("**", "") for n,a,k in st.calls))
        self.assertTrue(any(n=='html' and risks in a[0] for n,a,k in st.calls))
        self.assertTrue(any(n=='markdown' and 'quý I/2027' in a[0] for n,a,k in st.calls))
        self.assertTrue(any(n=='warning' for n,a,k in st.calls))
        self.assertFalse(any(n=='expander' and 'Đọc toàn bộ' in a[0] for n,a,k in st.calls))
        self.assertTrue(any(n=='expander' and a[0]=='Lịch sử luận điểm' for n,a,k in st.calls))
    def test_blank_notes_graceful(self):
        st=Recorder()
        with patch('stock_research_dashboard_v3064.archive_notes',return_value=[]):
            render_thesis(st,'IDC',{},ROOT/'data',date(2026,12,10))
        self.assertTrue(any(n=='caption' and 'Chưa có nhận định' in a[0] for n,a,k in st.calls))
        self.assertFalse(any(n=='columns' for n,a,k in st.calls))
    def test_app_events_hook(self):
        tree=ast.parse((ROOT/'app.py').read_text());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='page_stock')
        direct=[n for n in ast.walk(fn) if isinstance(n,ast.Call) and ast.unparse(n.func)=='_upcoming_events_below_chart']
        self.assertEqual(len(direct),1) # error fallback only
        cb=[n for n in ast.walk(fn) if isinstance(n,ast.Call) and ast.unparse(n.func)=='_render_company']
        self.assertEqual(len(cb),1);self.assertTrue(any(k.arg=='events' and ast.unparse(k.value)=='_upcoming_events_below_chart' for k in cb[0].keywords))
    def test_finance_filter_and_peer_same_page(self):
        src=(ROOT/'stock_onepage_v3060.py').read_text()
        self.assertIn("['4 quý','8 quý','12 quý','Theo năm']",src)
        self.assertIn("key='min3064_period_'+code",src)
        self.assertIn("render_peers(code,groups,root,frames_d,asof_prices)",src)
        self.assertIn("LNST mẹ và hợp nhất là hai chỉ tiêu riêng",src)
        self.assertIn('V3.0.6.8',src)
if __name__=='__main__':unittest.main()
