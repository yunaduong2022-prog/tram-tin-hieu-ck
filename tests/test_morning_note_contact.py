from datetime import date
from io import BytesIO
from unittest import TestCase
from unittest.mock import patch
from PIL import Image, ImageDraw
from morning_note_contact import NAME, ROLE, COMPANY, PHONE, PHONE_URI, TAGLINE
from morning_note_v1 import render_html
from morning_note_export_v1b import export, share_text


class Contact(TestCase):
    def setUp(self):
        self.args = (date(2026, 12, 30), {}, date(2026, 12, 29), [], {})

    def test_web_contact_both_themes(self):
        for dark in (False, True):
            html = render_html(*self.args, dark=dark)
            for value in (NAME, ROLE, COMPANY, PHONE, TAGLINE):
                self.assertIn(value, html)
            self.assertIn('href="'+PHONE_URI+'"', html)
            self.assertEqual(html.count(NAME), 1)
            self.assertEqual(html.count('Nguồn:'), 1)
            self.assertGreater(html.index('Nguồn:'), html.index(NAME))
            self.assertNotIn('mailto:', html)

    def test_export_and_text(self):
        rendered=[]
        original=ImageDraw.ImageDraw.text
        def spy(draw, xy, text, *args, **kwargs):
            rendered.append(text)
            return original(draw, xy, text, *args, **kwargs)
        with patch.object(ImageDraw.ImageDraw, 'text', spy):
            png, pdf=export(*self.args, 'Bản nháp')
        for value in (NAME, ROLE, COMPANY, PHONE, TAGLINE):
            self.assertIn(value, ' '.join(rendered))
        self.assertEqual(rendered.count(NAME),1)
        self.assertEqual(Image.open(BytesIO(png)).width,1440)
        self.assertTrue(pdf.startswith(b'%PDF'))
        shared=share_text(*self.args,'Bản nháp')
        self.assertIn(ROLE+' '+COMPANY,shared)
        self.assertIn(PHONE,shared)
        self.assertEqual(shared.count('Nguồn:'),1)
        self.assertGreater(shared.index('Nguồn:'),shared.index(NAME))

    def test_qr_asset_and_fallback(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from morning_note_contact import qr_data_uri
        with TemporaryDirectory() as td:
            asset=Path(td)/'zalo_qr.png'
            with patch('morning_note_contact.QR_PATH',asset):
                self.assertEqual(qr_data_uri(),'')
                self.assertNotIn('alt="Mã QR Zalo',render_html(*self.args))
                # Synthetic image is only for checking rendering, not a real QR.
                Image.new('RGB',(120,120),'white').save(asset)
                self.assertTrue(qr_data_uri().startswith('data:image/png;base64,'))
                for dark in (False,True):
                    self.assertIn('alt="Mã QR Zalo',render_html(*self.args,dark=dark))
                png,pdf=export(*self.args,'Bản nháp')
                self.assertTrue(pdf.startswith(b'%PDF'))
                self.assertEqual(Image.open(BytesIO(png)).width,1440)
                asset.write_bytes(b'invalid')
                self.assertEqual(qr_data_uri(),'')

    def test_selected_theme_export_and_qr(self):
        from morning_note_export_v1b import make_image
        from morning_note_contact import CONTACT_CSS
        self.assertIn('.min-mn.dark .mn-foot{background:#10231e', CONTACT_CSS)
        self.assertIn('.min-mn.dark .mn-contact-qr img{border-color:#35b579;background:#fff}', CONTACT_CSS)
        self.assertIn('class="min-mn dark"', render_html(*self.args, dark=True))
        for dark, expected in ((False,(255,255,255)), (True,(16,35,30))):
            im=make_image(*self.args,'Bản nháp',dark=dark)
            self.assertEqual(im.getpixel((5,im.height-2)),expected)
            png,pdf=export(*self.args,'Bản nháp',dark=dark)
            self.assertEqual(Image.open(BytesIO(png)).getpixel((5,im.height-2)),expected)
            self.assertTrue(pdf.startswith(b'%PDF'))

    def test_compact_source_on_all_outputs(self):
        quotes={'VNINDEX': {'price': 1571.66, 'source': 'CafeF'}}
        facts=[('GT khớp lệnh HOSE','10.231,4 tỷ','Người Quan Sát')]
        groups={'world': [], 'macro': [], 'company': []}
        args=(self.args[0],quotes,self.args[2],facts,groups)
        from morning_note_editor_v1h import source_line
        self.assertIn('CafeF',source_line(quotes,facts,groups))
        self.assertIn('Người Quan Sát',source_line(quotes,facts,groups))
        for dark in (False,True):
            html=render_html(*args,dark=dark)
            self.assertIn('Nguồn: Tổng hợp.',html)
            self.assertNotIn('CafeF',html)
            self.assertIn('Thanh khoản còn chênh nguồn',html)
            rendered=[]
            original=ImageDraw.ImageDraw.text
            def spy(draw,xy,text,*a,**kw):
                rendered.append(text)
                return original(draw,xy,text,*a,**kw)
            with patch.object(ImageDraw.ImageDraw,'text',spy):
                png,pdf=export(*args,'Bản nháp',dark=dark)
            notes=' '.join(rendered)
            self.assertIn('Nguồn: Tổng hợp.',notes)
            self.assertNotIn('CafeF',notes)
            self.assertIn('Thanh khoản còn chênh nguồn',notes)
            self.assertTrue(pdf.startswith(b'%PDF'))
        shared=share_text(*args,'Bản nháp')
        self.assertIn('Nguồn: Tổng hợp.',shared)
        self.assertNotIn('CafeF',shared)
