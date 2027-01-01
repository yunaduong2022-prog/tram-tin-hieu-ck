from copy import deepcopy
import unittest
from PIL import ImageChops
from test_morning_note_v1j10j_unified import C, fixture
from morning_note_unified_v1j10j import project, public_for_export
from morning_note_editions_v1j7 import marker, REVISED, OFFICIAL, DRAFT, REVIEW, REBUILT, state_of, public_label, SUFFIX
from morning_note_editor_v1h import draft_notice
from morning_note_v1 import render_html
from morning_note_export_v1b import make_image, share_text
from datetime import timedelta


class CleanPresentation(unittest.TestCase):
    def test_company_notes_removed_only_from_public_copy(self):
        g=project(fixture(), C.date(), C)
        g['company'][0]['summary'] += ' Góc nhìn nghiên cứu: Theo dõi TESTNOTE.'
        old=deepcopy(g)
        v=public_for_export(g,C.date())
        self.assertEqual(g,old)
        self.assertEqual(len(v['company']),7)
        for r,orig in zip(v['company'],old['company']):
            self.assertNotIn('Góc nhìn nghiên cứu:',r['summary'])
            self.assertEqual(r['summary'],orig['summary'].split(' Góc nhìn nghiên cứu:',1)[0].rstrip())
            for k in ('title','symbol','url','source','published_at'):
                self.assertEqual(r[k],orig[k])
        self.assertFalse(v['watch'])

    def test_status_display_only(self):
        s=marker(REVISED)
        self.assertEqual(state_of(s), REVISED)
        self.assertEqual(SUFFIX[REVISED],'_REVISION')
        self.assertEqual(public_label(s),'')
        self.assertEqual(draft_notice(s),'Nội dung tham khảo, không phải khuyến nghị đầu tư.')
        for state in (DRAFT, REVIEW, REBUILT):self.assertTrue(public_label(marker(state)))
        self.assertIn('không phát hành',draft_notice(marker(REVIEW)))

    def test_html_and_share_text(self):
        g=project(fixture(),C.date(),C)
        args=(C.date(),{},C.date()-timedelta(days=1),[],g)
        s=marker(REVISED);op='**Quan điểm thử nghiệm**\nGóc nhìn nghiên cứu: nội dung MIN tự nhập.'
        for output in (render_html(*args,status=s,opinion=op),share_text(*args,s,opinion=op)):
            self.assertNotIn('HIỆU CHỈNH · CHỜ CHỐT',output)
            self.assertNotIn('Bản hiệu chỉnh – chưa chốt, không phát hành',output)
            self.assertEqual(output.count('Góc nhìn nghiên cứu:'),1)
            self.assertIn('nội dung MIN tự nhập.',output)
            self.assertIn('không phải khuyến nghị đầu tư',output)
            for r in g['company']:self.assertIn(r['symbol'],output)

    def test_image_revision_has_no_extra_label_or_note(self):
        g=project(fixture(),C.date(),C)
        v=public_for_export(g,C.date())
        common=(C.date(),{},C.date()-timedelta(days=1),[])
        for dark in (False,True):
            a=make_image(*common,g,marker(REVISED),dark=dark,opinion='**Quan điểm thử nghiệm**')
            b=make_image(*common,v,marker(OFFICIAL),dark=dark,opinion='**Quan điểm thử nghiệm**')
            self.assertEqual(a.size,b.size)
            self.assertIsNone(ImageChops.difference(a,b).getbbox())

    def test_export_all_edition_states(self):
        from morning_note_export_v1b import export
        from PIL import Image
        from io import BytesIO
        g=project(fixture(),C.date(),C)
        common=(C.date(),{},C.date()-timedelta(days=1),[],g)
        for status in (marker(REVISED),marker(DRAFT),marker(REVIEW),marker(REBUILT),marker(OFFICIAL),''):
            with self.subTest(status=status):
                png,pdf=export(*common,status,dark=False)
                with Image.open(BytesIO(png)) as im:
                    im.verify()
                self.assertTrue(pdf.startswith(b'%PDF'))
