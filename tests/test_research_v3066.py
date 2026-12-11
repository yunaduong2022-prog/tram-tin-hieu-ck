"""Client-facing labels, financial presentation and single-page regressions."""
import ast,sys,unittest
from pathlib import Path
from datetime import date
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import stock_research_dashboard_v3064 as D
import stock_financial_history_v3063 as F
from stock_research_export_v3064 import build_model
from test_research_v3065 import Recorder
ASOF=date(2026,12,11)
NOTE=('IDC có nền tảng tài chính tốt.\n\nIDC đang nắm giữ hơn 7.000 tỷ đồng tiền mặt, cao hơn cả tổng nợ vay, tức là tiền mặt ròng dương hơn 1.500 tỷ. '
      'Thu nhập từ lãi tiền gửi ngân hàng quý III vừa rồi còn tăng vọt tới 82%. '
      'Nhìn vào kết quả quý III/2026, lợi nhuận của IDC có giảm nhẹ do đang ở nhịp chuyển giao. '
      'Kỳ vọng từ quý I/2027, doanh nghiệp bắt đầu đưa vào khai thác loạt quỹ đất mới với tổng quy mô lên tới 1.400 ha. '
      'Tóm lại, theo dõi vào đầu năm 2027.')
class ResearchVisual(unittest.TestCase):
    def test_named_idc(self):
        self.assertEqual([(k,v) for k,v,_ in D.named_highlights(NOTE)],[('Tiền mặt','hơn 7.000 tỷ đồng'),('Tiền mặt ròng','hơn 1.500 tỷ'),('Tăng trưởng thu nhập lãi tiền gửi','82%'),('Quỹ đất mới','1.400 ha')])
    def test_unlabeled_not_guessed(self):
        self.assertEqual(D.named_highlights('Dự kiến 82%. Mục tiêu 1.400 ha.'),[])
        self.assertEqual(D.named_highlights('Quỹ đất 80 ha.')[0][0],'Quỹ đất')
    def test_markup_keeps_note(self):
        out=D.emphasized_note(NOTE);self.assertEqual(out.replace('**',''),NOTE);self.assertIn('**82%**',out)
        self.assertEqual(D.emphasized_note('[Tiền mặt 7 tỷ](https://example.com)'), '[Tiền mặt 7 tỷ](https://example.com)')
    def test_milestones_compact_and_unique(self):
        out=D.compact_milestones(NOTE);self.assertEqual([t for t,_ in out],['quý III/2026','quý I/2027']);self.assertIn('1.400 ha',out[-1][1]);self.assertLessEqual(len(out[-1][1]),110)
        self.assertIn('Không',D.compact_milestones('Không kỳ vọng quý I/2027 có bàn giao.')[0][1])
    def test_client_labels_and_warning(self):
        st=Recorder()
        with patch.object(D,'archive_notes',return_value=[]):
            D.render_thesis(st,'IDC',dict(thesis=NOTE,risks='Rủi ro thuế quan.'),ROOT/'data',ASOF,{'parent_profit_vnd':-41.46})
        content='\n'.join(str(a[0]) for n,a,k in st.calls if a)
        for label in ('LUẬN ĐIỂM TRỌNG TÂM','ĐỘNG LỰC TĂNG TRƯỞNG','RỦI RO ĐẦU TƯ','Tiền mặt ròng','Phân tích chi tiết','Lịch sử luận điểm'):self.assertIn(label,content)
        for label in ('nguyên văn tác giả','Theo tác giả ·','TRÍCH NGUYÊN VĂN','Không tự kết luận','Chưa ghi ngày'):self.assertNotIn(label,content)
        self.assertTrue(any(n=='warning' for n,a,k in st.calls))
        self.assertTrue(any(n=='markdown' and a[0].replace('**','')==NOTE for n,a,k in st.calls))
    def test_financial_display_and_separate_scope(self):
        rows=F.source_rows('IDC',ROOT/'data','quarterly.csv',ASOF)
        p,t,q,y=D.period_metrics(rows,F.window(ASOF));html=D.financial_table(rows,p,t,q,y)
        for v in ('2.075,58','492,84','7.991,73','1.822,35','2.081,61','-41,46%','-44,92%','-7,53%','#e07880'):self.assertIn(v,html)
        data={'period':'Q3/2026','values':{'Doanh thu thuần TTM (tỷ)':7991.73,'LNST hợp nhất TTM (tỷ)':2081.61,'Tăng trưởng LNST TTM YoY (%)':-.96,'ROE TTM (%)':23.49}}
        main,details=D.separate_financial_facts(data,p,t,q,y)
        self.assertEqual(main,[('ROE TTM (%)',23.49)]);self.assertEqual(len(details),3)
        self.assertEqual(D.separate_financial_facts(dict(data,period='Q2/2026'),p,t,q,y)[1],[])
    def test_missing_not_hidden(self):
        m=dict.fromkeys(D.FIELDS);data={'period':'Q3/2026','values':{'LNST hợp nhất TTM (tỷ)':10}}
        self.assertEqual(D.separate_financial_facts(data,'2026-Q3',m,m,m)[0],list(data['values'].items()))
        self.assertIn('—',D.financial_table([],'2026-Q3',m,m,m))
    def test_export_language_and_original(self):
        model=dict(sources=[],sections=[('LUẬN ĐIỂM',[('','A')])]);out=build_model(model,{},dict(parent_profit_vnd=-1),'2026-Q3')
        self.assertEqual(out['sections'],model['sections']);self.assertNotIn('tác giả',str(out));self.assertNotIn('Chưa ghi',out['subtitle']);self.assertIn('Vietcap',str(out['sources']))
    def test_onepage(self):
        src=(ROOT/'stock_onepage_v3060.py').read_text(encoding='utf8');tree=ast.parse(src)
        self.assertNotIn('st.tabs(',src);self.assertIn('03 · Luận điểm đầu tư',src);self.assertIn('V3.0.6.6',src)
        self.assertEqual(sum(isinstance(n,ast.Call) and ast.unparse(n.func)=='st.subheader' for n in ast.walk(tree)),6)
if __name__=='__main__':unittest.main()
