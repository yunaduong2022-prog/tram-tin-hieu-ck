import unittest, copy, tempfile, os
from datetime import date
from pathlib import Path
from unittest.mock import Mock,patch
import morning_note_twostage_v1j2 as v
import morning_note_recovery_v1j5 as r
import morning_note_catchup_v1j3 as c
import morning_note_sync_v1j4 as s
from test_morning_note_v1j2_twostage import payload
DAY=date(2026,12,31); SESSION=date(2026,12,30)
URL='https://cafef.vn/du-lieu/hose-3053812/hose-diem-tin-giao-dich-ngay-30122026.chn'
VP='https://s3.vpbanks.com.vn/vpbanks/trung-tam-phan-tich/Daily%20recap/Daily%20Market%20Recap%2030.12.2026.pdf'
# Synthetic values exercising the observed bilingual report structure, NOT live EOD.
HTML='''<p>TỔNG HỢP THÔNG TIN GIAO DỊCH TRADING SUMMARY Date: 30/12/2026</p><table><tr><td>VNINDEX</td><td>1,574.46</td><td>2.80</td><td>0.18</td><td>10,001.23</td></tr></table><p>Giao dịch toàn thị trường Trading total Trading val. (bil. Dongs)</p><table><tr><td>Khớp lệnh</td><td>100</td><td>7,000</td></tr><tr><td>Thỏa thuận</td><td>50</td><td>3,000</td></tr><tr><td>Tổng</td><td>150</td><td>10,000</td></tr></table><p>Foreigner trading</p><table><tr><td>GTGD (tỷ đồng) Trading val. (bil. Dongs)</td><td>800</td><td>8%</td><td>600</td><td>6%</td><td>200</td></tr></table>'''
def sample():
    p=payload();p['session']=str(SESSION);p['facts']=[]
    for k,q in p['quotes'].items():q['day']=str(SESSION);q['observed_at']='2026-12-31T08:15:00+07:00';q['market_time']='2026-12-31T04:00:00+07:00'
    p['quotes']['VNINDEX']['price']=1574.46
    for g in p['groups'].values():
        for x in g:x['published_at']='2026-12-30T21:00:00+07:00'
    return p
class V1J5(unittest.TestCase):
    def test_new_schedule(self):
        self.assertEqual(v.cutoff(DAY).strftime('%H:%M'),'08:20')
        self.assertTrue(v.schedule_check('evening',DAY,v.at('2026-12-31T08:14:00+07:00'),catchup=True))
        self.assertTrue(v.schedule_check('morning',DAY,v.at('2026-12-31T08:15:00+07:00'),catchup=True))
        with self.assertRaises(ValueError):v.schedule_check('final',DAY,v.at('2026-12-31T08:19:00+07:00'),catchup=True)
        self.assertEqual(v.cutoff(date(2026,12,30)).strftime('%H:%M'),'07:30')
    def test_two_runs(self):
        e=v.at('2026-12-31T08:14:00+07:00');m=v.at('2026-12-31T08:15:00+07:00');f=v.at('2026-12-31T08:20:00+07:00')
        with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'MIN_MN_AUTO_PUBLISH_ENABLED':'false'}):
            store=v.Store(local=td);a=Path(td)/'archive';col=Mock(side_effect=[(sample(),e),(sample(),m)])
            for n in (e,m,f):c.run(store,a,now_fn=lambda:n,collector=col)
            self.assertEqual(col.call_count,2)
    def test_summary_scope(self):
        facts={k:value for k,value,_ in r.hose_summary(HTML,SESSION,1574.46,URL)}
        self.assertEqual(facts[r.TURN[0]],'10.000,00 tỷ');self.assertEqual(facts[r.FOREIGN[0]],'+200,00 tỷ')
        for bad in (HTML.replace('30/12/2026','29/12/2026'),HTML.replace('10,000</td>','10,001</td>'),HTML.replace('Giao dịch toàn thị trường','VNINDEX')):
            with self.assertRaises(ValueError):r.hose_summary(bad,SESSION,1574.46,URL)
    def test_priority_and_complementary(self):
        p=sample();a=s.market_part(p);b=copy.deepcopy(a);a['facts']=[(r.BREADTH[0],'200 tăng · 250 giảm · 70 đứng giá','Tin24h')];b['facts']=[(r.BREADTH[0],'201 tăng · 249 giảm · 70 đứng giá','VPBankS · tham khảo'),(r.PROP[0],'+10 tỷ','HOSE')]
        merged=r.merge(a,b,DAY);self.assertEqual(len(merged['facts']),2);self.assertIn('VPBankS',merged['facts'][0][2]);self.assertEqual(r.merge(merged,a,DAY),merged)
        b['facts']=r.hose_summary(HTML,SESSION,1574.46,URL);merged=r.merge(merged,b,DAY);self.assertFalse(v.market_errors(merged,DAY))
        b['facts']=[(k,x,'VPBankS · tham khảo') for k,x,_ in b['facts']];self.assertEqual(r.merge(merged,b,DAY),merged)
    def test_vp_exact_scope(self):
        text='Phiên 30/12/2026 VN-Index: 1.574,46 điểm. Độ rộng HOSE: 210 mã tăng, 236 mã giảm, 75 mã đứng giá. Tổng GTGD toàn HOSE: 10.000 tỷ đồng. GTGD khớp lệnh HOSE: 7.000 tỷ đồng. GTGD thỏa thuận HOSE: 3.000 tỷ đồng. Khối ngoại HOSE: mua ròng 200 tỷ đồng.'
        facts=r.vp_facts(text,SESSION,1574.46,VP);self.assertEqual(len(facts),6)
        self.assertEqual(r.vp_facts(text,SESSION,1570,VP),[])
        self.assertEqual(r.vp_facts(text.replace('30/12/2026','29/12/2026'),SESSION,1574.46,VP),[])
        p=s.market_part(sample());p['facts']=facts;self.assertIn('Whole-HOSE turnover not verified',v.market_errors(p,DAY))
    def test_existing_draft_recovery_no_news(self):
        p=sample();n=v.at('2026-12-31T00:35:00+07:00');old=v.stage_doc('evening',DAY,n,p,catchup=True)
        with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'MIN_MN_AUTO_PUBLISH_ENABLED':'false','MIN_MN_SYNC_MAIN':'false'}):
            store=v.Store(local=td);store.put(DAY,'evening',old);new=s.market_part(p);new['facts']=r.hose_summary(HTML,SESSION,1574.46,URL)
            with patch.object(s,'domestic',return_value=s.market_part(p)),patch.object(r,'recover',return_value=(new,{})) as rr,patch.object(v,'collect') as collect:
                res=s.smart_run(store,Path(td)/'archive',root=td,now_fn=lambda:n)
                self.assertIn('DRAFT REFRESHED',res['status']);collect.assert_not_called();rr.assert_called_once()
                s.smart_run(store,Path(td)/'archive',root=td,now_fn=lambda:n);rr.assert_called_once()
            self.assertEqual(store.get(DAY,'evening'),old)
