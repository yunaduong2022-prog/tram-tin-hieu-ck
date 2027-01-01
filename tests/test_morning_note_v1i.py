import unittest,tempfile,json,io
from pathlib import Path
from datetime import timedelta
from unittest.mock import patch,Mock
from botocore.exceptions import ClientError
from test_morning_note_v1b import D,S,C,row
import test_morning_note_v1b as fixtures
from morning_note_v1i import fresh_rows,previous_stories,with_foreign,with_liquidity,gate,backup_r2,audit
from morning_note_editor_v1h import lead_kpi,lead_heading
from morning_note_archive_v1b import snapshot,save_once

class V1I(unittest.TestCase):
    def test_fresh_strict_time_and_noise(self):
        good=row('Fed giữ lãi suất'); old={**good,'date':C-timedelta(hours=25)}; late={**good,'date':C+timedelta(minutes=1)}
        self.assertEqual(fresh_rows([good,old,late,{**good,'date':C.replace(tzinfo=None)},row('Từ 50 bộ tài liệu ở sân bay Mỹ đến 4,5 tỷ USD')],C,raw=True),[good])
    def test_prior_url_and_event(self):
        old={'title':'Tổng thống Trump lại chỉ trích Fed, kêu gọi cắt giảm lãi suất','summary':'Bản cũ','url':'https://example.org/old','published_at':(C-timedelta(days=1)).isoformat()}
        rows=[row('Ông Trump giục Fed giảm lãi suất'),row('Fed giữ lãi suất'),row('FPT công bố doanh thu',link='https://example.org/old?utm_source=a')]
        self.assertEqual([x['title'] for x in fresh_rows(rows,C,[old],raw=True)],['Fed giữ lãi suất'])
    def test_prior_archive(self):
        with tempfile.TemporaryDirectory() as td:
            day=D-timedelta(days=1); root=Path(td); root.joinpath(f'{day}.json').write_text(json.dumps({'date':str(day),'world':[{'title':'prior','published_at':(C-timedelta(days=1)).isoformat() }]}))
            self.assertEqual(len(previous_stories((root,),D,C)),1)
    def test_foreign_exact_missing_and_conflict(self):
        facts=[('GT giao dịch HOSE','100,0 tỷ','X'),('Khối ngoại HOSE','9 tỷ','unverified')]
        with patch('morning_note_v1i.foreign_exact',return_value=None):self.assertEqual(with_foreign(facts,S,Path('.')),facts[:1])
        with patch('morning_note_v1i.foreign_exact',return_value=dict(net=-2_000_000_000,trade_value=110_000_000_000,source='CafeF',detail_reconciled=True)):
            out=with_foreign(facts,S,Path('.')); self.assertIn(('Khối ngoại HOSE','-2,0 tỷ','CafeF'),out);self.assertTrue(any(k=='Đối chiếu tổng GTGD' for k,_,_ in out))
    def test_liquidity_no_inference(self):
        with patch('hose_public_v3310.history_result',return_value={str(S):dict(date=str(S),market='HOSE',close=1556.94,matched_value=10_000_000_000,deal_value=2_000_000_000,volume=100000)}):
            out=with_liquidity([],S,1556.94,allow_fetch=True);self.assertEqual(dict((k,v) for k,v,_ in out)['GT giao dịch HOSE'],'12,0 tỷ')
            self.assertEqual(with_liquidity([],S,100,allow_fetch=True),[])
    def test_gate_missing_conflict_time(self):
        q,g=fixtures.V1B().fixture();f=[(k,v,'TEST') for k,v in [('Độ rộng HOSE','1 tăng · 2 giảm · 3 đứng giá'),('GT giao dịch HOSE','12,0 tỷ'),('GT khớp lệnh HOSE','10,0 tỷ'),('GT thỏa thuận HOSE','2,0 tỷ'),('Khối ngoại HOSE','0,0 tỷ'),('Tự doanh HOSE','0,0 tỷ')]]
        self.assertEqual(gate(D,C,q,S,f,g,5,5,C),[])
        self.assertTrue(gate(D,C,q,S,f[:-1],g,5,5,C));self.assertTrue(gate(D,C,q,S,f,g,5,5,C+timedelta(hours=1)))
        self.assertTrue(gate(D,C,q,S,f+[('Đối chiếu tổng GTGD','x','x')],g,5,5,C))
    def test_registration_is_not_purchase(self):
        r={'symbol':'HHV','title':'HHV: Tập đoàn Đèo Cả đăng ký mua thêm 25 triệu cổ phiếu','summary':'Tập đoàn Đèo Cả đăng ký mua thêm 25 triệu cổ phiếu HHV.'}
        self.assertEqual(lead_kpi(r),('25 triệu','Cổ phiếu đăng ký mua'));self.assertEqual(lead_heading(r),'')
    def test_backup_conditional_and_conflict(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/f'{D}.json';p.write_bytes(b'{"test":1}');s3=Mock();conf={'prefix':'min-stock-data','bucket':'test-bucket'}
            self.assertEqual(backup_r2(p,s3=s3,conf=conf),'stored');self.assertEqual(s3.put_object.call_args.kwargs['IfNoneMatch'],'*')
            s3.put_object.side_effect=ClientError({'ResponseMetadata':{'HTTPStatusCode':412}},'PutObject');s3.get_object.return_value={'Body':io.BytesIO(p.read_bytes())};self.assertEqual(backup_r2(p,s3=s3,conf=conf),'already stored')
            s3.get_object.return_value={'Body':io.BytesIO(b'other')}
            with self.assertRaises(ValueError):backup_r2(p,s3=s3,conf=conf)
    def test_audit_no_stale_substitution(self):
        with tempfile.TemporaryDirectory() as td:self.assertIn('error',audit(S,Path(td)))
