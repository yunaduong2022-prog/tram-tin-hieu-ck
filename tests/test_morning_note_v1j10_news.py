import json,unittest
from unittest.mock import patch
from datetime import datetime
from morning_note_news_v1j10 import parse_article,discover,SafeRedirect

NOW=datetime.fromisoformat('2026-12-31T09:30:00+07:00')
URL='https://vietnambiz.vn/pvs.htm'
TITLE='PVS công bố kế hoạch doanh thu'
BODY='PVS dự kiến doanh thu năm 2027 đạt 25.000 tỷ đồng, tăng 10% so với kế hoạch năm trước.'
def html(title=TITLE,body=BODY,**kw):
    meta={'@type':'NewsArticle','headline':title,'description':'PVS công bố kế hoạch hoạt động năm tới.','datePublished':'2026-12-30T08:00:00+07:00',**kw}
    return '<script type="application/ld+json">'+json.dumps(meta)+'</script><article><p>'+body+'</p></article>'
class TestNews(unittest.TestCase):
    def test_body_and_qualifier(self):
        r,s=parse_article(html(),URL,NOW,'PVS');self.assertEqual(s,'verified_body');self.assertIn('25.000',r['desc']);self.assertIn('dự kiến',r['desc'])
        self.assertIsNone(parse_article(html(body=''),URL,NOW,'PVS')[0])
        self.assertIsNone(parse_article(html(body='PVS đạt doanh thu 25.000 tỷ đồng, tăng 10% so với cùng kỳ.'),URL,NOW,'PVS')[0])
        self.assertIsNone(parse_article(html(),URL,NOW,'GVR')[0])
    def test_timestamp(self):
        for date in ('2026-12-30T08:00:00','2027-01-01T08:00:00+07:00','2026-12-27T08:00:00+07:00'):
            self.assertIsNone(parse_article(html(datePublished=date),URL,NOW,'PVS')[0])
        self.assertIsNone(parse_article(html(dateModified='2027-01-01T08:00:00+07:00'),URL,NOW,'PVS')[0])
    def test_search_multiple_and_direct_rss(self):
        calls=[]
        def reader(u,search=False):
            calls.append((u,search))
            return '<rss><channel><item><link>'+URL+'</link></item></channel></rss>' if search else (html(),URL)
        rows,errors,a=discover([],['GVR','PVS','HDG'],NOW,reader=reader,include_topics=False)
        self.assertEqual(len(rows),1);self.assertEqual(a['watch_verified'],['PVS']);self.assertEqual(sum(s for _,s in calls),12);self.assertTrue(any('HDG' in e for e in errors))
    def test_redirect_guard(self):
        from urllib.request import Request
        redirect=SafeRedirect();req=Request(URL)
        self.assertIsNotNone(redirect.redirect_request(req,None,301,'',{},'https://www.vietnambiz.vn/pvs.htm'))
        with self.assertRaises(ValueError):redirect.redirect_request(req,None,301,'',{},'https://example.org/pvs')
    def test_contradicted_rss_excluded(self):
        r={'title':TITLE,'desc':BODY,'date':NOW,'link':URL,'source':'vietnambiz.vn'}
        def reader(u,search=False):return '<rss/>' if search else html(dateModified='2027-01-01T00:00:00+07:00')
        rows,_,_=discover([r],['GVR','PVS','HDG'],NOW,reader=reader,include_topics=False);self.assertFalse(rows)

class TestDraftRefresh(unittest.TestCase):
    def test_owner_revision_keeps_original_cutoff_and_market(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        import os
        from datetime import date
        import morning_note_twostage_v1j2 as v
        import morning_note_sync_v1j4 as sync
        from test_morning_note_v1j9 import p31
        from copy import deepcopy
        day=date(2026,12,31)
        with TemporaryDirectory() as td,patch.dict(os.environ,{'MIN_MN_OWNER_EDIT':'true','MIN_MN_OPINION_R2':'false','MIN_MN_AUTO_PUBLISH_ENABLED':'false'}):
            root=Path(td);base=v.Store(local=root/'stages');archive=root/'archive';p=p31()
            base.put(day,'morning',v.stage_doc('morning',day,NOW,p,catchup=True));original=base.get(day,'morning')
            new=deepcopy(p);new['rss_errors']=['test refresh']
            with patch.object(sync,'domestic',return_value=sync.market_part(p)),patch('morning_note_news_v1j10.refresh_payload',return_value=new) as refresh:
                result=sync.smart_run(base,archive,now_fn=lambda:NOW.replace(hour=10),fetch_main=False,manual_retry=True)
            self.assertIn('DRAFT NEWS REFRESHED',result['status']);self.assertEqual(refresh.call_args.args[1],NOW)
            revision=sync.RevisionStore(base).get(day,'morning');self.assertEqual(revision['observed_at'],original['observed_at']);self.assertEqual(revision['payload']['quotes'],original['payload']['quotes']);self.assertEqual(revision['payload']['facts'],original['payload']['facts']);self.assertEqual(base.get(day,'morning'),original);self.assertFalse((archive/f'{day}.json').exists())
