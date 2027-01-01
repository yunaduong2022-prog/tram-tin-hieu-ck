import tempfile,unittest,os,json
from pathlib import Path
from datetime import date,timedelta
from unittest.mock import patch,Mock
import morning_note_twostage_v1j2 as v
import morning_note_sync_v1j4 as sync
import morning_note_catchup_v1j3 as c
import morning_note_watch_v1j8 as w
from morning_note_news_v1j9 import parse_article,targeted
from morning_note_v1i import fresh_rows,news_hours
from test_morning_note_v1j2_twostage import payload
from test_morning_note_v1j8_watch import article

DAY=date(2026,12,31); E=v.at('2026-12-31T00:14:00+07:00');M=v.at('2026-12-31T09:31:00+07:00')

def p31():
    p=payload();p['session']='2026-12-30'
    for code in p['quotes']:p['quotes'][code]['day']=p['session']
    return p

class V1J9(unittest.TestCase):
    def test_actual_sync_default_collector_branch(self):
        # V1J8 passed injected collector tests but the real closure raised UnboundLocalError.
        with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'MIN_MN_AUTO_PUBLISH_ENABLED':'false','MIN_MN_OPINION_R2':'false'}):
            root=Path(td);store=v.Store(local=root/'stages');archive=root/'archive';p=p31()
            store.put(DAY,'evening',v.stage_doc('evening',DAY,E,p,catchup=True))
            w.save(v.Store(local=archive),DAY,['GVR','PVS','HDG'],M,expected=None)
            local=sync.market_part(p);local['facts']=[]
            with patch.object(sync,'domestic',return_value=local),patch('morning_note_recovery_v1j5.recover',side_effect=AssertionError('Do not discard valid evening EOD')),patch.object(v,'collect',return_value=(p,M)) as real:
                out=sync.smart_run(store,archive,now_fn=lambda:M,fetch_main=False)
            self.assertIn('DRAFT READY',out['status']);self.assertEqual(real.call_count,1)
            self.assertEqual(real.call_args.kwargs['watch_symbols'],['GVR','PVS','HDG']);self.assertEqual(real.call_args.kwargs['domestic_override']['facts'],[list(x) for x in p['facts']])
            self.assertIsNotNone(store.get(DAY,'morning'));self.assertEqual(store.get(DAY,'morning-attempt-1-result')['status'],'MORNING SAVED');self.assertFalse((archive/f'{DAY}.json').exists())
    def test_manual_retry_during_cooldown_and_logging(self):
        with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'MIN_MN_AUTO_PUBLISH_ENABLED':'false'}):
            s=v.Store(local=td);a=Path(td)/'archive';p=p31();col=Mock(side_effect=[TimeoutError('secret'),(p,M)])
            x=c.run(s,a,now_fn=lambda:M,collector=col)
            self.assertIn('BLOCKED',x['status']);r=s.get(DAY,'morning-attempt-1-result');self.assertEqual(r['type'],'TimeoutError');self.assertNotIn('secret',str(r))
            self.assertIn('cooldown',c.run(s,a,now_fn=lambda:M,collector=col)['status'])
            self.assertIn('DRAFT READY',c.run(s,a,now_fn=lambda:M,collector=col,manual_retry=True)['status']);self.assertIsNotNone(s.get(DAY,'morning'));self.assertEqual(col.call_count,2)
            c.run(s,a,now_fn=lambda:M,collector=col,manual_retry=True);self.assertEqual(col.call_count,2)
    def test_windows_and_previous_dedup(self):
        row=article('PVS','công bố dự án',1,'2026-12-29T08:00:00+07:00')
        self.assertFalse(fresh_rows([row],M,hours=news_hours('company',M)))
        self.assertTrue(fresh_rows([row],M,hours=news_hours('watch',M)))
        g=w.select({'world':[],'macro':[],'company':[]},['GVR','PVS','HDG'],M,pool=[row]);self.assertEqual(w.watch_rows(g)[0]['symbol'],'PVS');self.assertFalse(g['company'])
        self.assertEqual(w.preserve(g,{'world':[],'macro':[],'company':[]},M)['watch'],g['watch']);reused=w.select(g,['GVR','PVS','HDG'],M,previous=[row]);self.assertEqual(w.watch_rows(reused)[0]['url'],row['url']);self.assertTrue(w.watch_rows(reused)[0]['watch_reused']);self.assertFalse(reused['company'])
    def test_target_original_article_required(self):
        url='https://vietnambiz.vn/pvs.htm'
        html='<script type="application/ld+json">'+json.dumps({'@type':'NewsArticle','headline':'PVS công bố kế hoạch đầu tư','description':'PVS công bố kế hoạch đầu tư giai đoạn mới, mục tiêu doanh thu được trình bày cụ thể.','datePublished':'2026-12-29T14:34:00+07:00'})+'</script>'
        self.assertIsNotNone(parse_article(html,url,M,'PVS'));self.assertIsNone(parse_article(html,url,M,'GVR'))
        self.assertIsNone(parse_article(html.replace('+07:00',''),url,M,'PVS'));self.assertIsNone(parse_article(html,'https://evil.example/pvs.htm',M,'PVS'))
        self.assertIsNone(parse_article(html.replace('2026-12-29','2027-01-01'),url,M,'PVS'))
        def reader(u,search=False):return '<rss><channel><item><link>'+url+'</link></item><item><link>https://evil.example/x</link></item></channel></rss>' if search else html
        rows,errors=targeted(['GVR','PVS','HDG'],M,reader=reader);self.assertEqual(len(rows),1);self.assertEqual(rows[0]['link'],url);self.assertTrue(any('HDG' in e for e in errors))
    def test_missing_us_close_prevents_save(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);(root/'eod_prices.csv').write_text('Mã,Ngày,Giá đóng cửa\nGVR,30/12/2026,1\n',encoding='utf-8')
            with patch('morning_note_news_v1j9.live_quotes',return_value=[]),patch('morning_note_news_v1b.fetch') as news:
                with self.assertRaisesRegex(ValueError,'International close missing'):v.collect(DAY,'morning',p31(),root=root,domestic_override=sync.market_part(p31()),now_fn=lambda:M)
                news.assert_not_called()
