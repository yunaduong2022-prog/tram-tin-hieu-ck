import unittest, tempfile, os, copy, json
from pathlib import Path
from datetime import date,datetime,timedelta
from unittest.mock import patch,Mock
import morning_note_twostage_v1j2 as v

DAY=date(2026,12,30); SESSION=date(2026,12,29)
E=v.at('2026-12-29T21:10:00+07:00'); M=v.at('2026-12-30T07:10:00+07:00'); F=v.at('2026-12-30T07:30:00+07:00')

def story(title,group,when='2026-12-29T19:00:00+07:00',n=1):
    return dict(title=title,summary='Thông tin công bố cho biết mức tăng 15% so với cùng kỳ, phản ánh diễn biến kinh tế trong kỳ báo cáo.',url=f'https://cafef.vn/{group}-{n}.chn',source='cafef.vn',published_at=when,symbol='GVR' if group=='company' else '')

def payload():
    src='HOSE · Bảng giao dịch toàn thị trường · https://cafef.vn/example.chn'
    return dict(session=str(SESSION),quotes={k:dict(day=str(SESSION),price=1500,change=1.0,points=15,source='Test',observed_at=M.isoformat(),market_time='2026-12-30T04:00:00+07:00') for k in ('VNINDEX','VN30',*v.INTL)},facts=[('Độ rộng HOSE','282 tăng · 212 giảm · 70 đứng giá','HOSE'),('GT giao dịch HOSE','14.313 tỷ',src),('GT khớp lệnh HOSE','10.297 tỷ',src),('GT thỏa thuận HOSE','4.016 tỷ',src),('Khối ngoại HOSE','+557 tỷ','HOSE'),('Tự doanh HOSE','-31,8 tỷ','HOSE')],groups={'world':[story('Wall Street giảm điểm','world')],'macro':[story('Giải ngân đầu tư công tăng','macro')],'company':[story('GVR công bố kết quả kinh doanh','company')]},rss_ok=5,rss_total=5,morning_intl=list(v.INTL),distribution_confirmed=True)

class TwoStage(unittest.TestCase):
    def test_schedule(self):
        self.assertEqual(v.issue_for('evening',E),DAY)
        self.assertTrue(v.schedule_check('evening',DAY,E));self.assertTrue(v.schedule_check('morning',DAY,M));self.assertTrue(v.schedule_check('final',DAY,F))
        with self.assertRaises(ValueError):v.schedule_check('morning',DAY,F)
        with self.assertRaises(ValueError):v.schedule_check('evening',DAY,M)
    def test_unknown_calendar(self):
        with self.assertRaisesRegex(ValueError,'calendar year'):v.schedule_check('morning',date(2027,1,4),v.at('2027-01-04T07:10:00+07:00'))
    def test_weekend_and_holiday(self):
        self.assertFalse(v.schedule_check('morning',date(2026,12,26),v.at('2026-12-26T07:10:00+07:00')))
        self.assertFalse(v.schedule_check('morning',date(2026,9,2),v.at('2026-09-02T07:10:00+07:00')))
    def test_stage_tamper_parent(self):
        d=v.stage_doc('evening',DAY,E,payload());self.assertEqual(v.validate_stage(d,'evening',DAY),d['payload'])
        m=v.stage_doc('morning',DAY,M,payload(),d['sha256'])
        with self.assertRaises(ValueError):v.validate_stage(m,'morning',DAY,'bad')
        d['payload']['session']='2026-12-28'
        with self.assertRaises(ValueError):v.validate_stage(d,'evening',DAY)
    def test_immutable_local(self):
        with tempfile.TemporaryDirectory() as td:
            s=v.Store(local=td);d=v.stage_doc('evening',DAY,E,payload());s.put(DAY,'evening',d);s.put(DAY,'evening',d)
            self.assertEqual(s.get(DAY,'evening'),d)
            with self.assertRaises(ValueError):s.put(DAY,'evening',{'different':1})
    def test_two_runs_and_no_final_fetch(self):
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ,{'MIN_MN_AUTO_PUBLISH_ENABLED':'true','MIN_MN_DISTRIBUTION_CONFIRMED':'true'}):
            s=v.Store(local=Path(td)/'private');a=Path(td)/'public';p=payload();collector=Mock(side_effect=[(p,E),(p,M)])
            self.assertEqual(v.execute('evening',DAY,s,a,now_fn=lambda:E,collector=collector),'EVENING SAVED')
            self.assertFalse(a.exists());self.assertEqual(v.execute('morning',DAY,s,a,now_fn=lambda:M,collector=collector),'MORNING SAVED')
            self.assertFalse(a.exists());self.assertEqual(v.execute('final',DAY,s,a,now_fn=lambda:F,collector=collector),'FINAL SAVED')
            self.assertEqual(collector.call_count,2);self.assertTrue((a/f'{DAY}.json').exists())
            from morning_note_archive_v1b import load
            self.assertIsNotNone(load(a,DAY,F))
            before=(a/f'{DAY}.json').read_bytes();v.execute('final',DAY,s,a,now_fn=lambda:F,collector=collector);self.assertEqual(before,(a/f'{DAY}.json').read_bytes())
    def test_missing_stage_blocks(self):
        with tempfile.TemporaryDirectory() as td:
            s=v.Store(local=td)
            with self.assertRaises(ValueError):v.execute('morning',DAY,s,Path(td)/'archive',now_fn=lambda:M,collector=Mock())
    def test_no_publication_without_switch(self):
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ,{'MIN_MN_AUTO_PUBLISH_ENABLED':'false'}):
            s=v.Store(local=td);a=Path(td)/'archive';p=payload();c=Mock(side_effect=[(p,E),(p,M)])
            v.execute('evening',DAY,s,a,now_fn=lambda:E,collector=c);v.execute('morning',DAY,s,a,now_fn=lambda:M,collector=c)
            with self.assertRaisesRegex(ValueError,'not enabled'):v.execute('final',DAY,s,a,now_fn=lambda:F,collector=c)
            self.assertFalse(a.exists())
    def test_gate_conflict_missing_close(self):
        p=payload();self.assertEqual(v.final_errors(p,DAY),[])
        p['facts'][2]=('GT khớp lệnh HOSE','10.297 tỷ','VNINDEX')
        p['morning_intl']=[];p['rss_ok']=3;p['distribution_confirmed']=False
        e=';'.join(v.final_errors(p,DAY));self.assertIn('Whole-HOSE',e);self.assertIn('not refreshed',e);self.assertIn('coverage',e);self.assertIn('authorization',e)
    def test_intl_reject_partial(self):
        rows=[dict(symbol='^DJI',ok=True,days=['2026-12-28','2026-12-29'],points=[100,101],market_time=int(v.at('2026-12-29T23:00:00+07:00').timestamp()))]
        self.assertIn('^DJI',v.intl_quotes(rows,DAY,E,morning=False));self.assertNotIn('^DJI',v.intl_quotes(rows,DAY,M,morning=True))
        rows[0]['market_time']=int(v.at('2026-12-30T04:00:00+07:00').timestamp());self.assertIn('^DJI',v.intl_quotes(rows,DAY,M,morning=True))
    def test_news_retain_update_and_age(self):
        p=payload();old=p['groups'];res=v.news_merge(old,{},M);self.assertEqual(len(res['company']),1)
        new={'world':[story('Wall Street giảm điểm','world','2026-12-30T05:00:00+07:00',2)]}
        res=v.news_merge(old,new,M);self.assertEqual(res['world'][0]['url'],new['world'][0]['url'])
        res=v.news_merge(old,{},M+timedelta(days=1));self.assertEqual(res['world'],[])
    def test_verified_scope(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td)/'min_morning_note'/'verified_eod_v1j2';d.mkdir(parents=True)
            r=dict(date=str(SESSION),scope='HOSE_ALL',owner_verified=True,source_url='https://cafef.vn/report.chn',index_close=1500,total_vnd=100000000000,matched_vnd=70000000000,deal_vnd=30000000000)
            p=d/f'{SESSION}.json';p.write_text(json.dumps(r));self.assertEqual(len(v.load_verified_facts(td,SESSION,1500)),4)
            r['scope']='VNINDEX';p.write_text(json.dumps(r));
            with self.assertRaises(ValueError):v.load_verified_facts(td,SESSION,1500)
    def test_aligned_wall(self):
        p=payload();q={k:p['quotes'][k] for k in v.INTL[:3]};r=v.aligned_wall(p['groups'],q,M); self.assertEqual(len(r['world']),1);self.assertIn('29/12/2026',r['world'][0]['summary']);self.assertIn('đồng loạt tăng',r['world'][0]['title'])
    def test_workflow_schedule(self):
        w=(Path(__file__).resolve().parents[1]/'.github/workflows/min_morning_note_v1b.yml').read_text()
        for cron in ('0 14 * * 0-4','15 1 * * 1-5','20 1 * * 1-5'):self.assertIn(cron,w)
        self.assertIn('MIN_MN_V1J2_ENABLED',w);self.assertIn("Commit only newly finalized archive",w)
