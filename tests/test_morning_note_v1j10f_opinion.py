import os
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch, MagicMock
from io import BytesIO
from PIL import Image
from test_morning_note_v1j2_twostage import DAY, SESSION, E, F, payload
from morning_note_opinion_v1j6 import clean, save, latest, history, owner_editor, MAX_CHARS, MAX_LINES
from morning_note_opinion_format_v1j7 import html, paragraphs, TITLE
from morning_note_editor_v1h import title_without_ticker
from morning_note_twostage_v1j2 import Store
from morning_note_export_v1b import make_image, export, share_text

class V1J10F(unittest.TestCase):
    def test_limits(self):
        self.assertEqual(clean('a'*MAX_CHARS),'a'*MAX_CHARS)
        self.assertEqual(clean('\n'.join(['a']*MAX_LINES)).count('\n'),MAX_LINES-1)
        for text in ('a'*(MAX_CHARS+1),'\n'.join(['a']*(MAX_LINES+1)),'a\x00b'):
            with self.assertRaises(ValueError):clean(text)

    def test_preserve_by_day(self):
        text='**Một ý kiến tự do**\n\n- Dòng một\n- Dòng hai\n'+('Quan điểm mới. '*180)
        with tempfile.TemporaryDirectory() as td:
            store=Store(local=Path(td)); a=save(store,DAY,text,E)
            self.assertEqual(a['text'],text.strip());self.assertIsNone(latest(store,DAY+timedelta(days=1)))
            b=save(store,DAY,'',F,a['sha256']);self.assertEqual(b['version'],2)
            self.assertEqual(history(store,DAY)[0]['text'],text.strip())
            self.assertEqual(latest(store,DAY)['text'],'')
            self.assertEqual(html(b['text']),'')

    def test_layout_arbitrary_and_escaping(self):
        text='**Bối cảnh quốc tế**\nDXY 107,02\n\n- Chú ý <script>\n**Rủi ro mới:** Chưa rõ'
        out=html(text); self.assertIn(TITLE,out); self.assertIn('&lt;script&gt;',out);self.assertNotIn('<script>',out)
        self.assertIn('<strong>Bối cảnh quốc tế</strong>',out)
        self.assertTrue(paragraphs(text)[0][0]);self.assertTrue(paragraphs(text)[-1][0])
        self.assertNotIn('Hỗ trợ',out);self.assertEqual(html('  '),'')
        self.assertEqual(''.join(s for s,_ in paragraphs(text)[-1][1]),'Rủi ro mới: Chưa rõ')

    def test_editor_rejects_excess_without_writing(self):
        with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'MIN_MN_OWNER_EDIT':'true','MIN_MN_OPINION_R2':'false'}):
            st=MagicMock();st.date_input.return_value=DAY;st.text_area.return_value='a'*(MAX_CHARS+1);st.button.return_value=True
            self.assertEqual(owner_editor(st,Path(td),DAY,F,''),('',False))
            self.assertTrue(st.button.call_args.kwargs['disabled']);st.warning.assert_called_once()
            self.assertIsNone(latest(Store(local=Path(td)),DAY))

    def test_ticker_display_only(self):
        row={'title':'GVR đặt mục tiêu','symbol':'GVR'};self.assertEqual(title_without_ticker(row),'đặt mục tiêu');self.assertEqual(row['title'],'GVR đặt mục tiêu')
        self.assertEqual(title_without_ticker({'title':'CIG, DCL giải trình','symbol':'CIG'}),'CIG, DCL giải trình')
        self.assertEqual(title_without_ticker({'title':'PVS: Hợp đồng mới','symbol':'PVS'}),'Hợp đồng mới')

    def test_long_export_grows_and_footer_remains(self):
        p=payload();args=(DAY,p['quotes'],SESSION,p['facts'],p['groups'],'Bản nháp')
        # 100 lines, 9,999 characters; force a long opinion and a dynamic canvas.
        text='\n'.join(['a'*99]*100);self.assertEqual(len(text),9999)
        self.assertIn(text,share_text(*args,opinion=text))
        for dark in (False,True):
            short=make_image(*args,dark=dark,opinion='**Ngắn**')
            long=make_image(*args,dark=dark,opinion=text)
            self.assertGreater(long.height,short.height+5000)
            # Footer identical, including contact and QR, regardless of opinion length.
            from PIL import ImageChops
            self.assertIsNone(ImageChops.difference(short.crop((0,short.height-200,short.width,short.height)),long.crop((0,long.height-200,long.width,long.height))).getbbox())
        # V1J10F1: font-independent export verification
        reference = make_image(*args, dark=False, opinion=text)
        png, pdf = export(*args, dark=False, opinion=text)
        actual = Image.open(BytesIO(png)).convert('RGB')
        self.assertEqual(actual.size, reference.size)
        from PIL import ImageChops
        self.assertIsNone(
            ImageChops.difference(actual, reference).getbbox()
        )
        self.assertTrue(pdf.startswith(b'%PDF'))
