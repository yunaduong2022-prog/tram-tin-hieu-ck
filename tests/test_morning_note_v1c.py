import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import unittest,io,os
from unittest.mock import patch
from PIL import Image
from test_morning_note_v1b import D,S,C,row
from morning_note_news_v1b import rank
from morning_note_editor_v1c import duplicate,compact,bold_numbers
from morning_note_ai_v1c import rewrite_draft
from morning_note_export_v1b import export
import morning_note_v1 as m

class V1C(unittest.TestCase):
    def test_event_merge_and_distinct(self):
        a=row('Tổng thống Trump lại chỉ trích Fed, kêu gọi cắt giảm lãi suất',desc='Tổng thống Mỹ kêu gọi Fed giảm lãi suất.')
        b=row('Ông Trump lại giục Fed giảm lãi suất')
        c=row('Fed giữ nguyên lãi suất trong cuộc họp mới')
        out=rank([a,b,c],C,set())['world'];self.assertEqual(len(out),2)
        self.assertTrue(duplicate(a['title'],b['title']));self.assertFalse(duplicate(b['title'],c['title']))
    def test_company_from_lead(self):
        r=row('Sunshine Group vào bảng Prime Board của HoSE: Vốn hóa gần 2,3 tỷ USD',desc='Cổ phiếu KSF của Sunshine Group chuyển sàn. Vốn hóa 2,3 tỷ USD.')
        out=rank([r,row('Lãi suất liên ngân hàng giảm')],C,{'KSF'});self.assertEqual(out['company'][0]['symbol'],'KSF');self.assertEqual(len(out['macro']),1)
    def test_priority(self):
        out=rank([row('PNJ giảm sàn'),row('BSR công bố lợi nhuận 28.500 tỷ đồng',desc='Lợi nhuận trước thuế 28.500 tỷ đồng.')],C,{'BSR','PNJ'})
        self.assertEqual(out['company'][0]['symbol'],'BSR')
    def test_editor_escape_and_numbers(self):
        h=bold_numbers('Lợi nhuận 28.500 tỷ đồng (+51%) <img src=x>');self.assertIn('<strong>28.500 tỷ đồng</strong>',h);self.assertIn('<strong>+51%</strong>',h);self.assertNotIn('<img',h)
        r=compact(dict(title='FPT: công bố kết quả kinh doanh',summary='Doanh thu tăng 12%. Lợi nhuận tăng 9%. Câu thứ ba.',url='https://example.org/a'))
        self.assertEqual(r['summary'],'Doanh thu tăng 12%. Lợi nhuận tăng 9%.');self.assertEqual(r['url'],'https://example.org/a')
    def test_ai_opt_in_and_validation(self):
        g={'world':[dict(title='Fed giữ lãi suất 5%',summary='Lãi suất 5%.',url='https://example.org/a')],'macro':[],'company':[]}
        with patch.dict(os.environ,{'OPENAI_API_KEY':'','MIN_MN_AI_MODEL':''}):
            self.assertEqual(rewrite_draft(g,lambda *a:self.fail('API called'))[0],g)
        with patch.dict(os.environ,{'OPENAI_API_KEY':'dummy','MIN_MN_AI_MODEL':'test'}):
            bad=lambda *a:{'items':[{'id':0,'title':'Fed giữ lãi suất 6%','summary':'Lãi suất 6%.'}]}
            self.assertEqual(rewrite_draft(g,bad)[0],g)
            good=lambda *a:{'items':[{'id':0,'title':'Fed giữ lãi suất','summary':'Lãi suất 5%.'}]}
            revised,status=rewrite_draft(g,good);self.assertEqual(revised['world'][0]['url'],g['world'][0]['url']);self.assertIn('chưa duyệt',status)
    def test_export_and_web(self):
        q={code:dict(price=1556.94,change=-1.03,points=-16.20,day=str(S),source='TEST') for code,_ in m.LABELS}
        sample={'title':'Doanh thu tăng 12%','summary':'Lợi nhuận đạt 28.500 tỷ đồng. Doanh thu tăng 51%.','source':'TEST','published_at':C.isoformat(),'url':'https://example.org/a'}
        g={k:[{**sample,'symbol':('FPT' if k=='company' else '')} for _ in range(n)] for k,n in [('world',4),('macro',3),('company',4)]}
        facts=[('GT giao dịch HOSE','13.785,7 tỷ','CafeF · tổng GT theo nguồn')]
        png,pdf=export(D,q,S,facts,g,'TEST fixture'); im=Image.open(io.BytesIO(png));self.assertEqual(im.width,1440);self.assertGreater(im.height,900);self.assertLess(im.height,7000);self.assertTrue(pdf.startswith(b'%PDF'))
        html=m.render_html(D,q,S,facts,g);self.assertIn('<strong>28.500 tỷ đồng</strong>',html);self.assertIn('28/12/2026',html);self.assertIn('mn-tagline',html)

if __name__=='__main__':unittest.main()
