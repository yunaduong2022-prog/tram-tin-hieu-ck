import sys,unittest,tempfile,json
from pathlib import Path
from datetime import date
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import research_sector_v3051 as S
import research_collect_v3051 as C
import research_data_v301 as R
from watchlist import GROUPS
D=date(2026,12,9)
class Test3051(unittest.TestCase):
    def test_groups(self):
        for code,g in [('VRE','Thương mại – bán lẻ'),('VHM','Nhà ở – đô thị'),('KBC','Khu công nghiệp'),('MBB','Ngân hàng'),('SSI','Chứng khoán'),('FPT','Công nghệ'),('HPG','Thép'),('MSN','Đa ngành / chưa xác định')]:self.assertEqual(S.group_for(code,GROUPS),g)
    def test_delta(self):
        self.assertAlmostEqual(S.delta(125,100),25);self.assertIsNone(S.delta(100,0));self.assertIsNone(S.delta(100,-1));self.assertIsNone(S.delta(None,1))
    def test_bds_actual(self):
        g,items=S.sector_facts('VHM',GROUPS,asof=D);by={x['title']:x['text'] for x in items}
        self.assertIn('125.460,7',by['Người mua trả tiền trước ngắn hạn']);self.assertIn('247.302,8',by['Hàng tồn kho ròng']);self.assertIn('0,78',by['Đòn bẩy tài chính'])
        self.assertIn('QoQ: -12,6%',by['Người mua trả tiền trước ngắn hạn']);self.assertIn('YoY: +24,4%',by['Người mua trả tiền trước ngắn hạn'])
    def test_vre_model(self):
        _,items=S.sector_facts('VRE',GROUPS,asof=D);self.assertTrue(any('không phải chỉ tiêu cốt lõi' in x['text'] for x in items))
    def test_missing_and_future(self):
        with tempfile.TemporaryDirectory() as tmp:self.assertEqual(S.sector_facts('VHM',GROUPS,Path(tmp),D)[1],[])
        self.assertEqual(S.sector_facts('VHM',GROUPS,asof=date(2025,1,1))[1],[])
    def test_source_summary(self):
        notes=R.research_notes('VRE',asof=D);s=S.source_summary(notes);self.assertIn('Vietcap',s);self.assertEqual(s.count('Vietcap'),1);self.assertNotIn('\n',s)
    def test_url(self):
        for url in ('http://vietcap.com.vn/x','https://vietcap.com.vn.evil.test/x','https://user@vietcap.com.vn/x','https://vietcap.com.vn:99/x'):self.assertFalse(C.allowed(url,'vietcap.com.vn'))
        self.assertTrue(C.allowed('https://www.vietcap.com.vn/x','vietcap.com.vn'))
    def test_discovery(self):
        raw=b'<a href="/trung-tam-phan-tich/vhm-update">VHM - Update</a><a href="https://evil.test/trung-tam-phan-tich/x">VHM - Fake</a><a href="/trung-tam-phan-tich/news">Market VHM - news</a>'
        d=C.candidate_links(raw,'https://www.vietcap.com.vn/trung-tam-phan-tich/','vietcap.com.vn','/trung-tam-phan-tich/',{'VHM'});self.assertEqual(len(d),1)
    def test_hints(self):
        d=C.hints('Giá mục tiêu: 33.000 đồng; 29/10/2026; pháp lý; 31/02/2026');self.assertEqual(d['possible_targets_vnd'],[33000]);self.assertEqual(d['possible_dates'],['2026-10-29']);self.assertIn('pháp lý',d['topics'])
    def test_collector_no_publish(self):
        with tempfile.TemporaryDirectory() as t:
            dest=Path(t);raw=b'<a href="/trung-tam-phan-tich/vhm-update">VHM - Update</a>'
            with patch.object(C,'SOURCES',(('Vietcap','https://www.vietcap.com.vn/trung-tam-phan-tich/','vietcap.com.vn','/trung-tam-phan-tich/'),)),patch.object(C,'permitted',return_value=True),patch.object(C,'fetch',side_effect=[(raw,'text/html'),(b'<p>target price 33000</p>','text/html')]),patch.object(C.time,'sleep'):
                self.assertTrue(C.run(ROOT/'data',dest))
            d=json.loads((dest/'candidates.json').read_text());self.assertEqual(len(d),1);self.assertFalse(d[0]['reviewed']);self.assertEqual(d[0]['possible_targets_vnd'],[33000]);self.assertEqual(sorted(x.name for x in dest.iterdir()),['audit.json','candidates.json'])
    def test_zero_coverage(self):
        with tempfile.TemporaryDirectory() as t,patch.object(C,'permitted',return_value=False):self.assertFalse(C.run(ROOT/'data',Path(t)))
    def test_no_network_in_ui(self):
        for f in ('research_sector_v3051.py','stock_research_v301.py'):
            self.assertNotIn('research_collect_v3051', (ROOT/f).read_text())
