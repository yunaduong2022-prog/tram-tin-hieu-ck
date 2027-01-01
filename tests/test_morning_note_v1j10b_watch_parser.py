import gzip,json,tempfile,unittest
from pathlib import Path
from datetime import timedelta
from morning_note_news_v1j10 import decode_page,parse_article,discover,article_stamp,resolve_stamps
from morning_note_watch_v1j8 import select,watch_rows,preserve,card_rows,watch_meta
from morning_note_v1i import news_hours,filter_groups,watch_archive
from test_morning_note_v1j10_news import NOW,URL,html,TITLE,BODY
from test_morning_note_v1j8_watch import article

EMPTY={'world':[],'macro':[],'company':[]}
VALS=['GVR','PVS','HDG']
def dated(code,topic,n,days):
    return article(code,topic,n,(NOW-timedelta(days=days)).isoformat())

class Watch30(unittest.TestCase):
    def test_tiers_latest_material_and_daily_exclusion(self):
        rows=[dated('GVR','công bố dự án',1,6),dated('GVR','công bố lợi nhuận',2,3),dated('GVR','thay đổi phương thức gửi giấy mời',3,1),dated('PVS','ký hợp đồng',4,12),dated('HDG','công bố doanh thu',5,24),dated('HDG','công bố lợi nhuận',6,31),dated('PVS','công bố doanh thu',7,-1)]
        g=select(EMPTY,VALS,NOW,pool=rows)
        self.assertEqual([r['url'] for r in watch_rows(g)],[rows[i]['url'] for i in (1,3,4)])
        self.assertFalse(g['company']);self.assertEqual(filter_groups(g,NOW)['watch'],g['watch']);self.assertEqual(preserve(g,dict(EMPTY),NOW)['watch'],g['watch'])
        self.assertEqual(news_hours('watch',NOW),720);self.assertEqual(news_hours('company',NOW),48);self.assertEqual(news_hours('world',NOW),24)
    def test_archive_reuse_source_date_and_no_daily_leak(self):
        r=dated('GVR','công bố dự án',12,20)
        with tempfile.TemporaryDirectory() as td:
            day=NOW.date()-timedelta(days=18);path=Path(td)/f'{day}.json'
            path.write_text(json.dumps(dict(schema=2,date=str(day),cutoff=(NOW-timedelta(days=18)).isoformat(),company=[r])),encoding='utf8')
            history=watch_archive((td,),NOW.date(),NOW);self.assertEqual(history,[r])
        g=select(EMPTY,VALS,NOW,watch_history=history);self.assertTrue(watch_rows(g)[0]['watch_reused']);self.assertIn('Đã cập nhật trước đó',watch_meta(watch_rows(g)[0]));self.assertIn('CafeF',watch_meta(watch_rows(g)[0]));self.assertFalse(g['company'])
        self.assertEqual(len(card_rows(g)),3)
        from morning_note_watch_v1j8 import matches
        self.assertTrue(matches({'title':'PTSC ký hợp đồng mới'},'PVS'));self.assertTrue(matches({'title':'Hà Đô công bố kết quả kinh doanh'},'HDG'))
    def test_export_labels(self):
        from morning_note_v1 import render_html
        from morning_note_export_v1b import share_text,export
        from test_morning_note_v1j9 import p31,DAY
        p=p31();r=dated('GVR','công bố dự án',4,10);g=select(EMPTY,VALS,NOW,pool=[r]);args=(DAY,p['quotes'],p['session'],p['facts'],g)
        for out in (render_html(*args),share_text(*args,'Bản nháp')):
            self.assertNotIn('21/12/2026 · CafeF',out);self.assertIn('Nguồn: Tổng hợp.',out)
        self.assertIn('21/12/2026 · CafeF',watch_meta(watch_rows(g)[0]))
        png,pdf=export(*args,'Bản nháp');self.assertTrue(pdf.startswith(b'%PDF'));self.assertTrue(png.startswith(b'\x89PNG'))

class ParserRecovery(unittest.TestCase):
    def test_unicode_and_gzip(self):
        text='<html>Tiếng Việt</html>'
        self.assertEqual(decode_page(text.encode('utf-8-sig'),'ascii'),text)
        self.assertEqual(decode_page(text.encode('utf-16')),text)
        self.assertEqual(decode_page(gzip.compress(text.encode())),text)
        legacy='<html><meta charset="windows-1258">Tiê\u0301ng Viê\u0323t</html>'
        self.assertIn('Tiếng Việt',decode_page(legacy.encode('cp1258')))
        with self.assertRaises(UnicodeDecodeError):decode_page(b'\x00\x01bad')
    def test_timestamp_formats_and_cutoff(self):
        content='<meta property="og:title" content="'+TITLE+'"><time itemprop="datePublished" datetime="2026-12-18T08:00:00+07:00"></time><article><p>'+BODY+'</p></article>'
        r,state=parse_article(content,URL,NOW,'PVS',hours=720);self.assertEqual(state,'verified_body');self.assertEqual(r['date'].day,18)
        self.assertIsNone(parse_article(content,URL,NOW,'PVS',hours=48)[0])
        visible=content.replace('<time itemprop="datePublished" datetime="2026-12-18T08:00:00+07:00"></time>','<span class="publish-date">18/12/2026 08:00 GMT+7</span>')
        self.assertEqual(parse_article(visible,URL,NOW,'PVS',hours=720)[1],'verified_body')
        self.assertIsNone(article_stamp('18/12/2026 08:00'))
        self.assertEqual(resolve_stamps(['2026-12-18T08:00:00','2026-12-18T08:00:00+07:00']).day,18)
        self.assertIsNone(resolve_stamps(['2026-12-18T09:00:00','2026-12-18T08:00:00+07:00']))
        self.assertIsNone(resolve_stamps(['2026-12-18']))
        self.assertIsNone(parse_article(content.replace('2026-12-18T08:00:00+07:00','2026-12-31T10:00:00+07:00'),URL,NOW,'PVS',hours=720)[0])
        self.assertIsNone(parse_article(content.replace('2026-12-18T08:00:00+07:00','2026-11-01T08:00:00+07:00'),URL,NOW,'PVS',hours=720)[0])
    def test_discovery_watch_horizon_and_audit(self):
        def reader(u,search=False):return '<rss><channel><item><link>'+URL+'</link></item></channel></rss>' if search else html(datePublished='2026-12-12T08:00:00+07:00')
        rows,_,audit=discover([],VALS,NOW,reader=reader,include_topics=False)
        self.assertEqual(len(rows),1);self.assertEqual(audit['watch_verified'],['PVS']);self.assertEqual(audit['source'],'News Intelligence V1J10B');self.assertTrue(any(x['section']=='PVS' and x['state']=='verified_body' and x['url']==URL for x in audit['url_diagnostics']))
