from copy import deepcopy
from datetime import datetime, timedelta
import unittest
from morning_note_unified_v1j10j import choose, project, public_for_export, card_batches, FLAG
from morning_note_research_v1j10i import REVIEWED
from morning_note_watch_v1j10d import REVIEWED as WATCH
C = datetime.fromisoformat('2026-12-31T09:53:43+07:00')


def fixture():
    return dict(world=[], macro=[], company=deepcopy(REVIEWED), watch=[dict(symbol=k, story=deepcopy(r)) for k,r in WATCH.items()])


class UnifiedCompanies(unittest.TestCase):
    def test_seven_and_no_mutation(self):
        old=fixture(); orig=deepcopy(old)
        out=project(old,C.date(),C)
        self.assertEqual(old,orig)
        self.assertEqual(len(out['company']),7)
        self.assertEqual({x['symbol'] for x in out['company']}, {'IDC','DPM','QNS','PVT','GVR','PVS','HDG'})
        self.assertFalse(out['watch'])
        self.assertTrue(all(r[FLAG] for r in out['company']))
        self.assertEqual([len(r) for r in card_batches(out['company'])],[3,3])

    def test_reject_future_stale_and_bad(self):
        row=REVIEWED[0]
        bad={**row,'symbol':'PNJ','title':'PNJ thay đổi giấy mời họp','summary':'PNJ gửi giấy mời họp qua email vào năm 2027.','url':'https://cafef.vn/pnj-12345678.chn'}
        rows,_=choose([row, row, bad,{**REVIEWED[1],'published_at':(C+timedelta(seconds=1)).isoformat()},{**REVIEWED[2],'published_at':(C-timedelta(days=8)).isoformat()}],C)
        self.assertEqual([r['symbol'] for r in rows],['QNS'])

    def test_display_retains_seven(self):
        from morning_note_editor_v1h import display_groups
        out=project(fixture(),C.date(),C)
        self.assertEqual(len(display_groups(out)['company']),7)
        self.assertEqual(len(public_for_export(out,C.date())['company']),7)

    def test_future_selection_not_reserved(self):
        from morning_note_watch_v1j8 import select, watched
        t=C+timedelta(days=3)
        old=fixture()
        candidates=[{**r,'published_at':(t-timedelta(hours=12)).isoformat()} for r in old['company']]
        candidates += [{**s['story'],'symbol':s['symbol'],'published_at':(t-timedelta(hours=13)).isoformat()} for s in old['watch']]
        out=select(dict(world=[],macro=[],company=candidates),['GVR','PVS','HDG'],t)
        self.assertEqual(len(out['company']),7)
        self.assertEqual(watched(out),['GVR','PVS','HDG'])
        self.assertFalse(public_for_export(out,t.date())['watch'])

    def test_missing_slots_and_prior_day(self):
        old=fixture(); old['watch'][0]['story']=None
        out=project(old,C.date(),C)
        self.assertEqual(len(out['company']),6)
        self.assertEqual(project(old,C.date()-timedelta(days=1),C),old)

    def test_same_source_date_and_topic(self):
        old=fixture();out=project(old,C.date(),C)
        original={r['symbol']:r for r in old['company']}
        original.update({s['symbol']:s['story'] for s in old['watch']})
        for r in out['company']:
            for k in ('title','published_at','url','source'):
                self.assertEqual(r[k],original[r['symbol']][k])
            self.assertTrue(r['summary'].startswith(original[r['symbol']]['summary']))

    def test_partial_rows(self):
        self.assertEqual([len(r) for r in card_batches([1,2,3,4,5])],[3,1])
        self.assertEqual(card_batches([1]),[])

    def test_web_and_png_pdf_export(self):
        from morning_note_v1 import render_html
        from morning_note_export_v1b import make_image, export, share_text
        from PIL import Image,ImageChops
        from io import BytesIO
        out=project(fixture(),C.date(),C)
        args=(C.date(),{},C.date()-timedelta(days=1),[],out)
        for dark in (False,True):
            h=render_html(*args,dark,status='Bản nháp',opinion='**Quan điểm thử nghiệm**')
            self.assertNotIn('>Cổ phiếu theo dõi<',h)
            self.assertIn('Tin doanh nghiệp đáng chú ý',h)
            self.assertIn('data-count="7"',h)
            for r in out['company']: self.assertIn(r['symbol'],h)
            image=make_image(*args,'Bản nháp',dark=dark,opinion='**Quan điểm thử nghiệm**')
            png,pdf=export(*args,'Bản nháp',dark=dark,opinion='**Quan điểm thử nghiệm**')
            self.assertIsNone(ImageChops.difference(image.convert('RGB'),Image.open(BytesIO(png)).convert('RGB')).getbbox())
            self.assertTrue(pdf.startswith(b'%PDF'))
        self.assertNotIn('CỔ PHIẾU THEO DÕI',share_text(*args,'Bản nháp',opinion='**Quan điểm thử nghiệm**'))
