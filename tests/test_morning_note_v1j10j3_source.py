from copy import deepcopy
from datetime import timedelta
from io import BytesIO
from unittest import TestCase
from unittest.mock import patch
from PIL import Image, ImageChops, ImageDraw
from morning_note_v1 import render_html
from morning_note_export_v1b import export, make_image, share_text
from morning_note_editions_v1j7 import marker, REVISED
from morning_note_unified_v1j10j import project
from morning_note_quality_v1j10g import article_meta
from test_morning_note_v1j10j_unified import C, fixture


def sample():
    groups = project(fixture(), C.date(), C)
    for k in ('world','macro'):
        groups[k] = [dict(title=('Chứng khoán Mỹ biến động' if k=='world' else 'Giải ngân đầu tư công tăng mạnh'), summary=('Theo ACBS, ngày 28/12/2026 ghi nhận doanh thu tăng 17%.' if k=='world' else 'Ngày 28/12/2026, tổng vốn đầu tư công được công bố đạt 120.000 tỷ đồng.'), source='METADATA'+k.upper(), published_at='2026-12-29T08:00:00+07:00', url='https://example.org/'+k)]
    for i,r in enumerate(groups['company']):
        r['source']='METADATACOMPANY'+str(i)
    return groups


class FooterOnlySource(TestCase):
    def test_html_and_text_keep_body_links_and_one_footer(self):
        g=sample(); before=deepcopy(g)
        args=(C.date(),{},C.date()-timedelta(days=1),[],g)
        status=marker(REVISED)
        for dark in (False,True):
            h=render_html(*args,dark=dark,status=status,opinion='**Quan điểm MIN** Giữ nguyên.')
            t=share_text(*args,status,opinion='**Quan điểm MIN** Giữ nguyên.')
            for out in (h,t):
                self.assertEqual(out.count('Nguồn: Tổng hợp.'),1)
                self.assertNotIn('METADATA',out)
                self.assertNotIn('Mốc tổng hợp',out)
                self.assertIn('28/12/2026',out)
                self.assertIn('ACBS',out)
                self.assertIn('không phải khuyến nghị đầu tư',out)
                self.assertIn('Giữ nguyên.',out)
                for row in g['company']: self.assertIn(row['symbol'],out)
            self.assertIn('href="https://example.org/world"',h)
            self.assertIn('href="https://example.org/macro"',h)
            self.assertIn('data-count="7"',h)
            self.assertNotIn('class="mn-small">29/12/2026',h)
        self.assertEqual(g,before)

    def test_png_pdf_draw_no_metadata(self):
        g=sample(); before=deepcopy(g)
        args=(C.date(),{},C.date()-timedelta(days=1),[],g)
        status=marker(REVISED)
        original=ImageDraw.ImageDraw.text
        for dark in (False,True):
            drawn=[]
            def spy(draw,xy,text,*a,**kw):
                drawn.append(str(text)); return original(draw,xy,text,*a,**kw)
            with patch.object(ImageDraw.ImageDraw,'text',spy):
                png,pdf=export(*args,status,dark=dark,opinion='**Quan điểm MIN**')
            text=''.join(drawn)
            self.assertNotIn('METADATA',text)
            self.assertNotIn('Mốc tổng hợp',text)
            self.assertEqual(text.count('Nguồn: Tổng hợp.'),1)
            self.assertIn('28/12/2026',text)
            self.assertIn('ACBS',text)
            self.assertIn('Quan điểm MIN',text)
            self.assertTrue(pdf.startswith(b'%PDF'))
            with Image.open(BytesIO(png)) as im:
                self.assertEqual(im.width,1440)
                im.verify()
        self.assertEqual(g,before)

    def test_internal_metadata_unchanged(self):
        g=sample(); before=deepcopy(g)
        row=g['world'][0]
        self.assertEqual(article_meta(row),'29/12/2026 · METADATAWORLD')
        render_html(C.date(),{},C.date()-timedelta(days=1),[],g)
        self.assertEqual(g,before)

    def test_metadata_not_affect_image_layout(self):
        g=sample(); changed=deepcopy(g)
        for k in ('world','macro','company'):
            for r in changed[k]:
                r['source']='LONGMETADATA'*25
        args=(C.date(),{},C.date()-timedelta(days=1),[])
        a=make_image(*args,g,marker(REVISED)); b=make_image(*args,changed,marker(REVISED))
        self.assertEqual(a.size,b.size)
        self.assertIsNone(ImageChops.difference(a,b).getbbox())
