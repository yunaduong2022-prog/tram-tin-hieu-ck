import unittest,tempfile,copy,os,json
from pathlib import Path
from datetime import timedelta
from unittest.mock import patch,Mock
from io import BytesIO
from PIL import Image
from test_morning_note_v1j2_twostage import DAY,SESSION,E,M,F,payload
import morning_note_twostage_v1j2 as v
import morning_note_watch_v1j8 as w


def article(code,topic,n,when='2026-12-29T19:00:00+07:00',source='CafeF'):
    return dict(title=f'{code} {topic}',summary=f'{code} công bố thông tin chính thức về {topic}, số liệu trong kỳ báo cáo được trình bày cụ thể.',symbol=code,url=f'https://cafef.vn/news-{n}.chn',source=source,published_at=when)


def example():
    rows=[article('FPT','công bố lợi nhuận quý 4',1),article('GVR','mở rộng dự án khu công nghiệp',2),article('MBB','trả cổ tức bằng tiền',3),article('BSR','ký hợp đồng cung ứng',4),article('PHR','doanh thu tăng trưởng',5),article('KBC','phê duyệt dự án',6),article('HPG','tăng công suất nhà máy',7),article('PNJ','thay đổi phương thức gửi giấy mời',8)]
    p=payload();p['groups']['company']=rows;return p

class Watch(unittest.TestCase):
    def test_exact_three_unique(self):
        self.assertEqual(w.symbols([' phr ','KBC','hpg'],{'PHR','KBC','HPG'}),['PHR','KBC','HPG'])
        self.assertEqual(w.symbols(['','','']),[])
        for vals in (['PHR'],['PHR','PHR','HPG'],['PHR','KBC','ZZZ']):
            with self.assertRaises(ValueError):w.symbols(vals,{'PHR','KBC','HPG'})
    def test_six_plus_lead(self):
        p=example();g=w.select(p['groups'],['PHR','KBC','HPG'],M)
        self.assertEqual(len(g['company']),4);self.assertEqual(len(w.watch_rows(g)),3)
        self.assertEqual(w.watched(g),['PHR','KBC','HPG'])
        self.assertEqual(g['company'][0]['symbol'],'FPT')
        self.assertEqual(len({r['url'] for r in g['company']+w.watch_rows(g)}),7)
        from morning_note_editor_v1h import display_groups
        self.assertEqual(display_groups(g),g)
    def test_missing_future_stale_duplicate(self):
        p=example();r=article('HPG','công bố kết quả kinh doanh',100,'2026-12-30T08:00:00+07:00')
        p['groups']['company']=[x for x in p['groups']['company'] if x['symbol']!='HPG']+[r,article('HPG','trả cổ tức',101,'2026-12-27T08:00:00+07:00')]
        g=w.select(p['groups'],['PHR','KBC','HPG'],M)
        self.assertIsNone(g['watch'][2]['story']);self.assertEqual(len(w.card_rows(g)),3)
        self.assertTrue(w.card_rows(g)[2]['missing']);self.assertNotIn('url',w.card_rows(g)[2]);self.assertEqual(len(g['company']),4)
    def test_targeted_candidates_beyond_top(self):
        row=article('HPG','công bố công suất mới',90);raw=[dict(title=row['title'],desc=row['summary'],date=row['published_at'],source=row['source'],link=row['url'])]
        self.assertEqual(len(w.candidate_rows(raw,M,['HPG'])),1)
        self.assertFalse(w.candidate_rows(raw,M,['KBC']))
        self.assertFalse(w.candidate_rows(raw,M,['HPG'],previous=[row]))
        self.assertFalse(w.candidate_rows([{**raw[0],'date':'2026-12-29T19:00:00'}],M,['HPG']))
    def test_storage_and_default_effective(self):
        with tempfile.TemporaryDirectory() as td:
            s=v.Store(local=td);vals=['PHR','KBC','HPG'];other=['FPT','BSR','GVR'];g=w.select(example()['groups'],vals,M)
            d=w.save(s,DAY,vals,M,expected=None,result=g,asof=M);df=w.save(s,w.DEFAULT_KEY,vals,M,expected=None,effective=DAY)
            self.assertEqual(w.selected(s,DAY+timedelta(days=1)),vals);self.assertIsNone(w.selected(s,DAY-timedelta(days=1)))
            w.save(s,w.DEFAULT_KEY,other,M,expected=df['sha256'],effective=DAY+timedelta(days=1))
            self.assertEqual(w.selected(s,DAY),vals);self.assertEqual(w.selected(s,DAY+timedelta(days=1)),other)
            w.save(s,DAY,other,M,expected=d['sha256']);self.assertEqual(w.history(s,DAY)[0]['result'],g)
            with self.assertRaises(ValueError):w.save(s,DAY,vals,M,expected=d['sha256'])
    def test_archive_exports_and_no_overwrite(self):
        from morning_note_archive_v1b import snapshot,save_once,load
        from morning_note_export_v1b import export,share_text
        from morning_note_v1 import render_html
        p=example();g=w.select(p['groups'],['PHR','KBC','HPG'],M);args=(DAY,p['quotes'],SESSION,p['facts'],g)
        for dark in (False,True):
            h=render_html(*args,dark,status='Bản nháp',opinion='Ý kiến riêng');self.assertIn('Cổ phiếu theo dõi',h);self.assertIn('Ý kiến riêng',h)
            for code in ['PHR','KBC','HPG']:self.assertIn(code,h)
            png,pdf=export(*args,'Bản nháp',dark=dark,opinion='Ý kiến riêng');im=Image.open(BytesIO(png));self.assertLess(im.height,10000);self.assertTrue(pdf.startswith(b'%PDF'))
        self.assertIn('CỔ PHIẾU THEO DÕI',share_text(*args,'Bản nháp'))
        with tempfile.TemporaryDirectory() as td:
            doc=snapshot(DAY,F,p['quotes'],SESSION,p['facts'],g,'Bản lưu',F);doc['opinion']='Ý kiến riêng';path=save_once(td,doc);before=path.read_bytes()
            result=load(td,DAY,F);self.assertEqual(result['groups']['watch'],g['watch']);self.assertEqual(result['opinion'],'Ý kiến riêng');self.assertEqual(before,path.read_bytes())
    def test_final_keeps_slots_and_only_two_collects(self):
        p=example();p['groups']=w.select(p['groups'],['PHR','KBC','HPG'],E)
        with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'MIN_MN_AUTO_PUBLISH_ENABLED':'true','MIN_MN_DISTRIBUTION_CONFIRMED':'true','MIN_MN_OPINION_R2':'false'}):
            s=v.Store(local=Path(td)/'private');a=Path(td)/'archive';c=Mock(side_effect=[(p,E),(p,M)])
            v.execute('evening',DAY,s,a,now_fn=lambda:E,collector=c);v.execute('morning',DAY,s,a,now_fn=lambda:M,collector=c);v.execute('final',DAY,s,a,now_fn=lambda:F,collector=c)
            self.assertEqual(c.call_count,2)
            doc=json.loads((a/f'{DAY}.json').read_text(encoding="utf-8"));self.assertEqual(len(doc['watch']),3);self.assertEqual(len(doc['company']),4)
    def test_final_blocks_changed_watchlist(self):
        p=example();p['groups']=w.select(p['groups'],['PHR','KBC','HPG'],E)
        with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'MIN_MN_AUTO_PUBLISH_ENABLED':'true','MIN_MN_DISTRIBUTION_CONFIRMED':'true','MIN_MN_OPINION_R2':'false'}):
            s=v.Store(local=Path(td)/'private');a=Path(td)/'archive';c=Mock(side_effect=[(p,E),(p,M)])
            v.execute('evening',DAY,s,a,now_fn=lambda:E,collector=c);v.execute('morning',DAY,s,a,now_fn=lambda:M,collector=c)
            w.save(v.Store(local=a),DAY,['FPT','BSR','GVR'],M,expected=None)
            with self.assertRaisesRegex(ValueError,'watchlist changed'):v.execute('final',DAY,s,a,now_fn=lambda:F,collector=c)
            self.assertFalse((a/f'{DAY}.json').exists())
    def test_preserve_smart_refresh_and_private_only(self):
        from morning_note_editorial_v1j4 import curate
        from morning_note_v1i import filter_groups
        p=example();g=w.select(p['groups'],['PHR','KBC','HPG'],M)
        self.assertEqual(curate(g)['watch'],g['watch']);self.assertEqual(filter_groups(g,M)['watch'],g['watch'])
        with patch.dict(os.environ,{'MIN_MN_OWNER_EDIT':'false'}):
            self.assertEqual(w.owner_editor(Mock(),Path('/unneeded'),DAY,M,M,[],g,[],Mock()),(g,False))
