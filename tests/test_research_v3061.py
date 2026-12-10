import unittest,tempfile,sys,importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import stock_onepage_v3060 as S
import stock_peer_fa_v3061 as P

class SharedResearch(unittest.TestCase):
    def test_same_file_as_livestream(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=Path(tmp);(r/'nhan_dinh_ma').mkdir();p=r/'nhan_dinh_ma/GVR.md'
            p.write_text('# GVR\nLuận điểm riêng\n\n## Rủi ro\nĐất\nGhi chú cho người dẫn: riêng tư\nKhông hiển thị\n## Triển vọng\nCập nhật',encoding='utf8')
            a=S.livestream_note('gvr',r);self.assertIn('Luận điểm riêng',a);self.assertIn('## Rủi ro',a);self.assertIn('Cập nhật',a);self.assertNotIn('Không hiển thị',a);self.assertEqual(S.livestream_note('AAA',r),'')
            p.write_text('Mới',encoding='utf8');self.assertEqual(S.livestream_note('GVR',r),'Mới')
    def test_bad_code(self):
        with self.assertRaises(ValueError):S.livestream_note('../GVR')
    def test_render_uses_shared_source(self):
        src=(ROOT/'stock_onepage_v3060.py').read_text();self.assertIn('shared=livestream_note(code,root)',src);self.assertIn('if not shared else',src);self.assertIn('render_peers(code,groups,root,frames_d,asof_prices)',src)
    def test_points_pass_through(self):
        data={'B':dict(v={'roe':9},points={'roe':4,'pb_hist':None},coverage=10,score=None),'A':dict(v={'roe':20,'pb':1.1,'pb_hist':1.2},points={'roe':10,'pb_hist':3},coverage=15,score=13)}
        a,b=P.records(data,{'roe':10,'pb_hist':5},{'roe':'ROE','pb_hist':'P/B lịch sử'},'B');self.assertEqual(a[0]['Mã'],'B');self.assertIsNone(b[0]['P/B lịch sử /5']);self.assertEqual(b[1]['Điểm FA'],13);self.assertEqual(a[1]['P/B'],1.1);self.assertEqual(b[1]['ROE /10'],10)
    @unittest.skipUnless(importlib.util.find_spec('pandas'),'pandas not installed')
    def test_real_engines(self):
        for code in ('MBB','KDH','SSI','GMD','PVT','HPG','GAS','DCM','MWG'):
            with self.subTest(code=code):
                name,label,m,u=P.engine_for(code);self.assertIn(code,u)
                results,basis=P.result_set(name,m,code,u)
                if not results:
                    if code=='MBB':continue
                    self.assertIn(name,('oil_fa','fertilizer_fa','port_fa','shipping_fa','steel_fa'))
                    self.assertIsNone(m.lookup(code)[0]);continue
                self.assertIn(code,results);a,b=P.records(results,m.WEIGHTS,{},code)
                self.assertEqual(a[0]['Mã'],code);self.assertEqual(b[0]['Điểm FA'],results[code]['score'])
                self.assertTrue(all(f'{k} /{w:g}' in b[0] for k,w in m.WEIGHTS.items()))
    def test_no_ai_or_api(self):
        for f in ('stock_peer_fa_v3061.py','stock_onepage_v3060.py'):
            s=(ROOT/f).read_text();self.assertNotIn('OPENAI_API_KEY',s);self.assertNotIn('requests.get',s)
if __name__=='__main__':unittest.main()
