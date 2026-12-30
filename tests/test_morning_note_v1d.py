import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import unittest,tempfile
from datetime import date
from unittest.mock import patch
from test_morning_note_v1b import D,S,C,row
from morning_note_research_v1d import report_links,before_day,fetch_research
from morning_note_editor_v1d import market_narrative,company_name_hits,editorial_note
from morning_note_news_v1b import rank
from morning_note_archive_v1b import snapshot,load,save_once
import morning_note_v1 as m

class V1D(unittest.TestCase):
    def test_tcbs_listing_fixture(self):
        html='''<main><div><div>28/12/2026</div><h3>Đề xuất áp lại VAT với xăng dầu từ 2027</h3><a href="/wp-content/uploads/test.pdf">Xem báo cáo</a><a href="/wp-content/uploads/test.pdf">Tải file</a></div><div><div>29/12/2026</div><h3>Triển vọng ngành năm 2027 và cập nhật mới</h3><a href="/wp-content/uploads/new.pdf">Tải file</a></div><div><h3>Báo cáo không có ngày xuất bản</h3><a href="/wp-content/uploads/no-date.pdf">Tải</a></div></main>'''
        rows=report_links(html,'TCBS Research'); self.assertEqual(len(rows),2); prior=before_day(rows,D);self.assertEqual(len(prior),1);self.assertEqual(prior[0]['report_date'],str(S));self.assertNotIn('published_at',prior[0]);self.assertTrue(prior[0]['url'].endswith('test.pdf'))
    def test_vietcap_listing_and_host(self):
        html='''<a href="/trung-tam-phan-tich/ban-tin-28">Bản tin chứng khoán 28/12/2026 - Thị trường hôm nay Thị Trường 28/12/2026</a><a href="https://bad.example/a">Bản tin chứng khoán 28/12/2026 - Tin không đúng nguồn</a>'''
        rows=report_links(html,'Vietcap');self.assertEqual(len(rows),1);self.assertEqual(rows[0]['report_date'],str(S));self.assertNotIn('Thị Trường 28',rows[0]['title'])
        self.assertFalse(before_day([{**rows[0],'url':'https://bad.example/x'}],D))
    def test_failure_is_visible(self):
        with patch('morning_note_research_v1d.urlopen',side_effect=OSError('offline')):
            rows,health=fetch_research();self.assertFalse(rows);self.assertEqual([x['state'] for x in health],['error','error'])
    def test_names_with_no_ticker_in_lead(self):
        items=[row('Sunshine Group vào bảng Prime Board của HoSE',desc='Vốn hóa 2,3 tỷ USD.'),row('Lãi suất liên ngân hàng giảm')]
        for codes in ({'KSF'},set()):
            out=rank(items,C,codes);self.assertEqual(len(out['macro']),1);self.assertEqual(len(out['company']),1);self.assertEqual(out['company'][0]['symbol'],'KSF' if codes else '')
    def test_market_narrative_and_color(self):
        facts=[('Độ rộng HOSE','108 tăng · 398 giảm · 57 đứng giá','TEST'),('GT giao dịch HOSE','13.785,7 tỷ','CafeF'),('Khối ngoại HOSE','+176,9 tỷ','CafeF'),('Tự doanh HOSE','-353,9 tỷ','HOSE')]
        s=market_narrative(facts);self.assertIn('398 mã giảm',s);self.assertIn('13.785,7 tỷ đồng',s);self.assertIn('Khối ngoại mua ròng 176,9 tỷ đồng và tự doanh bán ròng 353,9 tỷ đồng',s);self.assertNotIn('theo nguồn dữ liệu hiện tại',s);self.assertNotIn('khớp lệnh',s);self.assertIn('Chưa đủ',market_narrative([]))
        html=m.render_html(D,{},S,facts,{});self.assertIn('mn-market-copy',html);self.assertIn('mn-summary{color:#fff!important}',html);self.assertIn('Áp lực bán chiếm ưu thế',html)
    def test_forecast_keeps_uncertainty(self):
        r=editorial_note({'title':'Dòng tiền tiết kiệm có thể quay lại cổ phiếu','summary':'Chỉ cần 5% lượng tiền gửi đáo hạn quay lại.'});self.assertNotIn('Góc nhìn từ nguồn tin',r['summary']);self.assertTrue(r['summary'].startswith('Kịch bản phân tích:'));self.assertIn('Chỉ cần 5%',r['summary'])
    def test_archive_research_backward_compatible(self):
        q={c:dict(price=1000,change=0,points=0,day=str(S),source='TEST') for c,_ in m.LABELS};g={k:[] for k in ('world','macro','company')}
        r={'title':'Test report','source':'TCBS Research','url':'https://www.tcbs.com.vn/test.pdf','report_date':str(S)}
        with tempfile.TemporaryDirectory() as td:
            doc=snapshot(D,C,q,S,[],g,'TEST',C,[r],[{'source':'TCBS Research','state':'ok'}]);save_once(td,doc);saved=load(td,D,C);self.assertEqual(saved['research'],[r]);self.assertEqual(saved['research_health'][0]['state'],'ok')

if __name__=='__main__':unittest.main()
