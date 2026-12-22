import ast,unittest,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from stock_reading_v313 import neutral_conclusion,model_html,period_readout,peer_readout
class Reading313(unittest.TestCase):
    def test_neutral_preserves_score(self):
        c={'kind':'green','verdict':'ƯU TIÊN MUA','score':47,'text':'mua','avail':['D']}
        out=neutral_conclusion(c,{'D':{'enough':True,'dir':1}})
        self.assertEqual(out['score'],47);self.assertNotIn('MUA',out['verdict']);self.assertIn('thiếu dữ liệu',out['text']);self.assertEqual(c['verdict'],'ƯU TIÊN MUA')
        self.assertIsNone(neutral_conclusion(None,{}))
    def test_model_labels(self):
        h=model_html('Mục tiêu kịch bản 1 39,9; Vùng vào dự kiến 36,1; Cắt lỗ nếu sai 34,7')
        self.assertNotIn('Mục tiêu',h);self.assertNotIn('Vùng vào',h);self.assertIn('39,9',h)
    def test_period_missing(self):
        self.assertEqual(period_readout(['Q1','Q2'],[None,5]),'')
        self.assertIn('-50,0%',period_readout(['Q1','Q2'],[10,5]))
        self.assertIn('không tính %',period_readout(['Q1','Q2'],[-1,5]))
    def test_peers(self):
        self.assertIn('thấp hơn',peer_readout({'Tăng trưởng LNST (%)':-2},{'Tăng trưởng LNST (%)':1}))
        self.assertEqual(peer_readout({},{}),'')
    def test_summary_and_detail(self):
        tree=ast.parse((ROOT/'app.py').read_text());f=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='page_stock');s=ast.unparse(f)
        self.assertIn('neutral_conclusion(_conc, A)',s);self.assertIn('dict(a, fc=None)',s);self.assertTrue(any(isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == 'render_context' and [ast.unparse(arg) for arg in call.args] == ['st', '_price_ctx'] and {kw.arg: ast.unparse(kw.value) for kw in call.keywords} == {'quote': '_min3191_quote'} for call in ast.walk(f)))
        self.assertIn('backtest_card(',s);self.assertIn('Mô hình ATR · số liệu nghiên cứu',s)
if __name__=='__main__':unittest.main()
