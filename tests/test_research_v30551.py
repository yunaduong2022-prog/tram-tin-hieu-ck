import sys,unittest,tempfile,json,csv
from pathlib import Path
from datetime import date
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import corporate_events_v30551 as E
import research_context_v30551 as C
import research_data_v301 as R
import stock_events_v3055 as S
import earnings_calendar_v30551 as K
ASOF=date(2026,12,9)
U='https://vsdc.vn/vi/ad/202019'

def html_notice(code='GVR',title='Chi trả cổ tức năm 2025 bằng tiền',pub='30/10/2026',rec='11/11/2026',body='Ngày thanh toán: 10/12/2026',typ='Cổ phiếu'):
 return f'''<h3>{code}: {title}</h3><p>Cập nhật ngày {pub} - 09:41:40</p><p>Thông báo về ngày đăng ký cuối cùng để thực hiện quyền</p><table><tr><td>Mã chứng khoán:</td><td>{code}</td></tr><tr><td>Loại chứng khoán:</td><td>{typ}</td></tr><tr><td>Ngày đăng ký cuối cùng:</td><td>{rec}</td></tr></table><p>Lý do mục đích:</p><p>{title}</p><p>- Tỷ lệ thực hiện: 4%/cổ phiếu (400 đồng)</p><p>- {body}</p><h4>Tin cùng tổ chức</h4><p>Ngày thanh toán: 01/01/2027</p>'''

class EventValidation(unittest.TestCase):
 def test_cash_notice(self):
  rows,hold=E.parse_notice(html_notice(),U,'GVR',ASOF,date(2026,11,11));self.assertIsNone(hold);self.assertEqual([r['kind'] for r in rows],['record_date','dividend']);self.assertEqual(rows[1]['start'],'2026-12-10');self.assertFalse(rows[1]['reviewed']);self.assertTrue(rows[1]['verified_fields']);self.assertIn('400 đồng',rows[1]['detail'])
 def test_meeting_tentative(self):
  rows,h=E.parse_notice(html_notice(title='Tổ chức Đại hội đồng cổ đông bất thường năm 2026',pub='12/11/2026',rec='27/11/2026',body='Thời gian thực hiện: Dự kiến ngày 29/12/2026'),'https://vsdc.vn/vi/ad/202572','GVR',ASOF);self.assertEqual(rows[1]['status'],'tentative');self.assertEqual(rows[1]['start'],'2026-12-29')
 def test_wrong_symbol_date_type(self):
  for text,rec in [(html_notice(code='AAA'),None),(html_notice(pub='10/12/2026'),None),(html_notice(typ='Trái phiếu'),None),(html_notice(),date(2026,11,12))]:
   with self.assertRaises(ValueError):E.parse_notice(text,U,'GVR',ASOF,rec)
 def test_no_payment_inference(self):
  rows,h=E.parse_notice(html_notice(body='Địa điểm thực hiện: 10/12/2026'),U,'GVR',ASOF);self.assertEqual(len(rows),1);self.assertEqual(rows[0]['kind'],'record_date')
 def test_amendment_hold(self):
  rows,h=E.parse_notice(html_notice(title='Điều chỉnh ngày thanh toán cổ tức năm 2025'),U,'GVR',ASOF);self.assertFalse(rows);self.assertEqual(h['record_date'],'2026-11-11')
 def test_rights_ranges(self):
  rows,h=E.parse_notice(html_notice(title='Quyền mua cổ phiếu',body='Thời gian chuyển nhượng quyền mua: từ 14/12/2026 đến 28/12/2026</p><p>- Thời gian đăng ký và nộp tiền mua cổ phiếu: 14/12/2026 đến 05/01/2027'),U,'GVR',ASOF);self.assertEqual(len(rows),3);self.assertEqual(rows[2]['end'],'2027-01-05')
 def test_discovery_day_and_stock(self):
  raw='<table><tr><th>STT</th></tr><tr><td>1</td><td>11/11/2026</td><td>GVR</td><td>VN000000GVR1</td><td><a href="/vi/ad/202019">GVR: Chi trả cổ tức năm 2025 bằng tiền</a></td><td>Cổ phiếu</td></tr></table><p>Hiển thị: 1 - 1 / 5 bản ghi</p>'
  d,t=E.discovery(raw,E.CAL,{'GVR'},date(2026,11,11));self.assertEqual(len(d),1);self.assertEqual(t,5);self.assertFalse(E.discovery(raw,E.CAL,{'GVR'},date(2026,11,12))[0]);self.assertFalse(E.article_url('https://evil.vn/vi/ad/202019'))
 def test_seed_auto_and_holds(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);m=root/'stock_events';m.mkdir();(m/'GVR.json').write_bytes((R.ROOT/'stock_events/GVR.json').read_bytes());self.assertEqual(len(S.upcoming('GVR',root,ASOF)),2);a=root/'stock_events_auto';a.mkdir();rows,h=E.parse_notice(html_notice(),U,'GVR',ASOF);state=dict(symbol='GVR',events=rows,holds=[]);(a/'GVR.json').write_text(json.dumps(state));self.assertEqual(len(S.upcoming('GVR',root,ASOF)),2)
   state['holds']=[dict(symbol='GVR',record_date='2026-11-11',published='2026-12-08',url=U,title='Điều chỉnh')];(a/'GVR.json').write_text(json.dumps(state));self.assertEqual(len(S.upcoming('GVR',root,ASOF)),1)
   state['holds']=[];state['events'][1]['verified_fields']=False;(m/'GVR.json').unlink();(a/'GVR.json').write_text(json.dumps(state));self.assertFalse(S.upcoming('GVR',root,ASOF))
 def test_merge_same_notice_conflict(self):
  rows,h=E.parse_notice(html_notice(),U,'GVR',ASOF);state=dict(symbol='GVR',events=rows,holds=[]);new=dict(rows[1],start='2026-12-11');s=E.merge_state(state,[new],[],ASOF);self.assertEqual(len(s['holds']),1);self.assertEqual(s['events'],rows)
 def test_secondary_never_verified(self):
  raw='<table><tr><td>09/12/2026</td><td>10/12/2026</td><td>22/12/2026</td><td>VHC</td><td>Trả cổ tức bằng tiền mặt</td></tr></table>';r=E.secondary_discovery(raw,'https://www.bsc.com.vn/lich-thi-truong/','BSC',{'VHC'},ASOF);self.assertEqual(len(r),1);self.assertEqual(r[0]['status'],'pending_review')

class ResearchContinuity(unittest.TestCase):
 def test_original_notes(self):
  self.assertIn('biến động lớn',R.archived_note('GVR',R.ROOT/'research_baseline_v30551'))
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);d=root/'research_baseline_v30551/nhan_dinh_ma';d.mkdir(parents=True);(d/'GVR.md').write_text('old');self.assertEqual(C.legacy_note('GVR',root),'old');d=root/'stock_research';d.mkdir();(d/'GVR.json').write_text(json.dumps(dict(withdrawn_sections=['legacy_note'])));self.assertFalse(C.legacy_note('GVR',root))
 def test_facts_not_inferred(self):
  q=next(x for x in C.facts('GVR',asof=ASOF) if x['source']=='lnst_quy.csv');self.assertIn('Q2/26',q['values']);self.assertNotIn('Q3/26',q['values']);self.assertTrue(C.public_context('GVR',asof=ASOF));self.assertFalse(C.public_context('AAA',asof=ASOF));self.assertTrue(C.reports('GVR',asof=ASOF));self.assertTrue(all('target_vnd' not in x for x in C.reports('GVR',asof=ASOF)))
 def test_index_preserves_previous(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);(root/'company_directory.csv').write_text('symbol,company_name\nGVR,GVR\n');r=dict(symbol='GVR',broker='Vietcap',title='GVR report',url='https://vietcap.com.vn/x',report_date='2026-12-04',quality='candidate',target_vnd=32200,evidence=['private']);self.assertEqual(C.build_index([r],root),1);self.assertEqual(C.build_index([dict(r,url='https://vietcap.com.vn/y')],root),1);a=C.reports('GVR',root,ASOF);self.assertEqual(len(a),2);self.assertTrue(all('evidence' not in x and 'target_vnd' not in x for x in a))
 def test_earnings_requires_two_actual_years(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);p=root/'earnings_disclosures_verified.csv';self.assertFalse(K.estimate('GVR',root,ASOF));p.write_text('symbol,year,quarter,published,url,verified\nGVR,2024,4,2025-01-22,https://x.vn/a,true\n');self.assertFalse(K.estimate('GVR',root,ASOF));p.write_text(p.read_text()+'GVR,2025,4,2026-01-24,https://x.vn/b,true\n');a=K.estimate('GVR',root,ASOF);self.assertEqual(a[0]['date'],date(2027,1,23));self.assertEqual(len(a[0]['basis']),2)
