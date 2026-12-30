import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import unittest,tempfile,io
from datetime import date,datetime,timedelta
from PIL import Image
import morning_note_v1 as m
from morning_note_news_v1b import parse_rss,rank
from morning_note_archive_v1b import snapshot,load,save_once,eligible
from morning_note_export_v1b import export,share_text

D=date(2026,12,29); S=date(2026,12,28); C=datetime(2026,12,29,7,30,tzinfo=m.VN)

def row(title,hour=6,link=None,desc='Thông tin được công bố trong báo cáo kiểm thử.'):
    return dict(title=title,desc=desc,link=link or 'https://example.org/'+str(abs(hash(title))),date=C.replace(hour=hour,minute=0),source='example.org')

class V1B(unittest.TestCase):
    def test_rss_offset(self):
        xml=b'<rss><channel><item><title>Fed</title><pubDate>Tue, 29 Dec 2026 01:00:00 GMT</pubDate><link>https://example.org/a</link></item><item><title>No zone</title><pubDate>Tue, 29 Dec 2026 01:00:00</pubDate></item></channel></rss>'
        items=parse_rss(xml,'example.org');self.assertEqual(len(items),1);self.assertEqual(items[0]['date'].hour,8);self.assertFalse(rank(items,C,set())['world'])
    def test_ranking(self):
        items=[row('Người Mỹ chi 7 tỷ USD mua đồ chơi hộp mù'),row('Phố Wall giảm điểm, cổ phiếu công nghệ bị bán'),row('Lãi suất liên ngân hàng giảm'),row('FPT công bố lợi nhuận'),row('Fed giảm lãi suất',8),row('29/12: Đọc gì trước giờ giao dịch chứng khoán?'),row('Thanh khoản cải thiện, cổ phiếu đảo chiều phiên sáng HOSE')]
        out=rank(items,C,{'FPT','GDP','FDI'});self.assertEqual([x['title'] for x in out['world']],['Phố Wall giảm điểm, cổ phiếu công nghệ bị bán']);self.assertEqual(len(out['macro']),1);self.assertEqual(out['company'][0]['symbol'],'FPT')
    def test_naive_rejected_and_dedupe(self):
        a=row('Fed giữ lãi suất');b={**a,'date':C.replace(tzinfo=None)}
        self.assertFalse(rank([b],C,set())['world']);self.assertEqual(len(rank([a,{**a,'link':'https://example.org/b'}],C,set())['world']),1)
    def fixture(self):
        quotes={code:dict(price=1556.94 if code=='VNINDEX' else 1646.54,change=-1.03,points=-16.20,day=str(S),source='TEST fixture') for code,_ in m.LABELS}
        groups=rank([row('Phố Wall giảm điểm, cổ phiếu công nghệ bị bán'),row('Lãi suất liên ngân hàng giảm'),row('FPT công bố lợi nhuận')],C,{'FPT'})
        return quotes,groups
    def test_gate(self):
        q,g=self.fixture();self.assertTrue(eligible(D,C,q,S,g,5,5,C));self.assertFalse(eligible(D,C,q,S,g,4,5,C));self.assertFalse(eligible(D,C,q,S-timedelta(days=3),g,5,5,C));self.assertFalse(eligible(D,C,q,S,g,5,5,C-timedelta(minutes=1)))
    def test_snapshot_immutable(self):
        q,g=self.fixture()
        with tempfile.TemporaryDirectory() as td:
            doc=snapshot(D,C,q,S,[('Độ rộng','108 tăng','TEST')],g,'test',C);save_once(td,doc)
            with self.assertRaises(FileExistsError):save_once(td,doc)
            saved=load(td,D,C);self.assertEqual(saved['session'],S);self.assertEqual(saved['quotes']['VNINDEX']['price'],1556.94);self.assertEqual(saved['groups']['company'][0]['symbol'],'FPT');self.assertIsNone(load(td,D,C-timedelta(minutes=1)))
    def test_export(self):
        q,g=self.fixture();facts=[('GT giao dịch HOSE','13.785,7 tỷ','CafeF · tổng GT theo nguồn, không gán là khớp lệnh')]
        png,pdf=export(D,q,S,facts,g,'TEST fixture');self.assertTrue(pdf.startswith(b'%PDF'));im=Image.open(io.BytesIO(png));self.assertEqual(im.width,1440);self.assertGreater(im.height,900);self.assertLess(im.height,7000);self.assertIn('1.556,94',share_text(D,q,S,facts,g,'TEST fixture'))
    def test_nav_source_contract(self):
        import ast
        path=m.ROOT/'nav.py';tree=ast.parse(path.read_text(encoding='utf-8'))
        menu=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='MENU' for t in n.targets))
        self.assertEqual(list(menu)[:2],['Trang chủ','Bản tin sáng']);self.assertNotIn('Bản tin sáng',menu['Thị trường']);self.assertIn('if main == "Bản tin sáng"', (m.ROOT/'app.py').read_text(encoding='utf-8'))

if __name__=='__main__':unittest.main()
