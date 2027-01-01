import unittest,tempfile,os,copy,json
from pathlib import Path
from datetime import date
from unittest.mock import patch,Mock
import morning_note_twostage_v1j2 as v
import morning_note_opinion_v1j6 as o
import morning_note_reconcile_v1j6 as r
from test_morning_note_v1j2_twostage import DAY,E,M,F,payload
from test_morning_note_v1j5_recovery import sample,DAY as D31,SESSION as S30

class V1J6(unittest.TestCase):
    def test_reviewed_reconcile(self):
        facts=r.reconcile(r.reviewed(S30),S30,1574.46)
        f={k:x for k,x,_ in facts}
        self.assertEqual(f[r.TURN[0]],'10.436,84 tỷ');self.assertEqual(f[r.TURN[1]],'7.092,34 tỷ');self.assertEqual(f[r.TURN[2]],'3.344,50 tỷ')
        self.assertEqual(f[r.FOREIGN],'+236,77 tỷ');self.assertEqual(f['Tỷ trọng thỏa thuận'],'32,0%')
        p=sample();p['facts']=facts+[('Độ rộng HOSE','210 tăng · 236 giảm · 103 đứng giá','Tin24h'),('Tự doanh HOSE','+868,37 tỷ','HOSE')]
        self.assertFalse(v.market_errors(p,D31))
    def test_conflict_wrong_scope_and_duplicate_provider(self):
        rows=r.reviewed(S30);bad=copy.deepcopy(rows);bad[1]['values'][r.TURN[0]]='11000'
        self.assertNotIn(r.TURN[0],[x[0] for x in r.reconcile(bad,S30,1574.46)])
        self.assertFalse(r.reconcile([rows[0],rows[0]],S30,1574.46))
        bad=copy.deepcopy(rows);bad[1]['scope']='VNINDEX'
        self.assertNotIn(r.TURN[0],[x[0] for x in r.reconcile(bad,S30,1574.46)])
        self.assertFalse(r.reconcile(rows,date(2026,12,29),1574.46))
    def test_vp_priority(self):
        rows=r.reviewed(S30);vp={**rows[0],'source':'VPBankS','url':'https://s3.vpbanks.com.vn/report.pdf'};vp['values']=dict(vp['values']);vp['values'][r.FOREIGN]='236.80'
        self.assertTrue(all('VPBankS https://' in x[2] for x in r.reconcile(rows+[vp],S30,1574.46)))
    def test_opinion_versions_and_date(self):
        with tempfile.TemporaryDirectory() as td:
            store=v.Store(local=td);a=o.save(store,DAY,'Ý kiến A',E);b=o.save(store,DAY,'Ý kiến B',M,a['sha256']);c=o.save(store,DAY,'',F,b['sha256'])
            self.assertEqual([x['text'] for x in o.history(store,DAY)],['Ý kiến A','Ý kiến B','']);self.assertIsNone(o.latest(store,D31))
            with self.assertRaises(ValueError):o.save(store,DAY,'stale',F,a['sha256'])
            self.assertEqual(c['version'],3)
    def test_finalize_snapshot_immutable(self):
        with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'MIN_MN_AUTO_PUBLISH_ENABLED':'true','MIN_MN_DISTRIBUTION_CONFIRMED':'true','MIN_MN_OPINION_R2':'false'}):
            store=v.Store(local=Path(td)/'stages');a=Path(td)/'archive';op=o.owner_store(a);x=o.save(op,DAY,'Quan điểm của chủ sở hữu',E);p=payload();col=Mock(side_effect=[(p,E),(p,M)])
            for phase,when in [('evening',E),('morning',M),('final',F)]:v.execute(phase,DAY,store,a,now_fn=lambda:when,collector=col)
            target=a/f'{DAY}.json';before=target.read_bytes();self.assertEqual(json.loads(before)['opinion'],'Quan điểm của chủ sở hữu');o.save(op,DAY,'Hiệu chỉnh riêng',F,x['sha256']);self.assertEqual(target.read_bytes(),before)
            from morning_note_archive_v1b import load
            self.assertEqual(load(a,DAY,F)['opinion'],'Quan điểm của chủ sở hữu');self.assertEqual(col.call_count,2)
    def test_render_escaping_and_exports(self):
        from morning_note_v1 import render_html
        from morning_note_export_v1b import make_image,share_text
        p=payload();args=(DAY,p['quotes'],date(2026,12,29),p['facts'],p['groups']);text='Rủi ro <script>alert(1)</script>\nKiểm soát rủi ro.'
        html=render_html(*args,opinion=text);self.assertIn('QUAN ĐIỂM THỊ TRƯỜNG | MIN',html);self.assertIn('&lt;script&gt;',html);self.assertNotIn('<script>alert(1)</script>',html)
        self.assertNotIn('QUAN ĐIỂM THỊ TRƯỜNG | MIN',render_html(*args));self.assertIn(text,share_text(*args,'',opinion=text))
        for dark in (False,True):self.assertGreater(make_image(*args,'',dark=dark,opinion=text).height,make_image(*args,'',dark=dark).height)
    def test_no_owner_controls_public(self):
        with patch.dict(os.environ,{'MIN_MN_OWNER_EDIT':'false'}):
            st=Mock();self.assertEqual(o.owner_editor(st,Path('.'),DAY,F,'gốc'),('gốc',False));st.expander.assert_not_called()
    def test_live_adapter_synthetic(self):
        html='''<h1>Phiên 30/12/2026 VN-Index 1.574,46</h1><p>Giá trị khớp lệnh đạt 7.092,34 tỷ đồng (-30,68%). Cộng thêm giao dịch thỏa thuận đạt 3.344,50 tỷ đồng, tổng giá trị giao dịch toàn sàn HOSE đạt 10.436,84 tỷ đồng.</p>'''
        tin='<h1>30/12/2026 1.574,46</h1><p>Thanh khoản khớp lệnh HOSE 7.092 tỷ Khối ngoại trên HOSE Mua ròng 237 tỷ</p>'
        rows,errors=r.live_rows(S30,1574.46,lambda u,n:(html if 'newninh' in u else tin).encode());self.assertFalse(errors);self.assertEqual(len(rows),2);self.assertIn(r.TURN[0],rows[0]['values']);self.assertFalse(r.reconcile(rows,S30,1574.46))

    def test_final_reads_remote_opinion_store(self):
        # Same interface used by R2-backed Store; no cloud credentials in tests.
        with tempfile.TemporaryDirectory() as td:
            cloud=v.Store(local=Path(td)/'simulated_cloud');cloud.s3=object()
            saved=o.save(cloud,DAY,'Ý kiến trên kho riêng',E)
            self.assertEqual(o.final_opinion(cloud,Path(td)/'other',DAY),saved)
            self.assertFalse((Path(td)/'other').exists())
