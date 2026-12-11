import sys,unittest,tempfile,json,csv
from datetime import date
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import research_publish_v3055 as P
import research_pipeline_v3055 as L
import research_sources_v3055 as S
import research_data_v301 as R
ASOF=date(2026,12,9)
U='https://acbs.com.vn/report'
E='Doanh thu tăng 20%.'
def doc(**kw):return dict({'report_id':'id','symbol':'VRE','broker':'ACBS','url':U,'sha256':'hash','report_date':'2026-11-10','scoped':True,'quality':'candidate','target_vnd':42400,'target_evidence':['Giá mục tiêu 42.400 đồng'],'evidence':[{'excerpt':E}],'pdf_read':[]},**kw)
def decision(**kw):return dict({'report_id':'id','sha256':'hash','url':U,'report_date':'2026-11-10','reviewer':'Human','verified_original':True,'publication_authorized':True,'section':'targets','target_vnd':42400},**kw)
class Preserve(unittest.TestCase):
 def test_existing_snapshot_preserved(self):
  for c in ('VRE','FPT','MBB','SSI','HPG'):
   a=R.research_notes(c,asof=ASOF);b=R.research_notes(c,R.ROOT/'research_baseline_v3055',ASOF);self.assertEqual(a,b);self.assertTrue(a['thesis']);self.assertTrue(a['risks'])
 def test_missing_primary(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);base=root/'research_baseline_v3055/stock_research';base.mkdir(parents=True);(base/'VRE.json').write_bytes((R.ROOT/'stock_research/VRE.json').read_bytes());n,rec=P.saved_notes('VRE',root,ASOF);self.assertEqual(len(n['thesis']),5);self.assertIn('thesis',rec)
   p=root/'stock_research';p.mkdir();(p/'VRE.json').write_text(json.dumps({'symbol':'VRE','withdrawn_sections':['thesis']}));n,rec=P.saved_notes('VRE',root,ASOF);self.assertFalse(n['thesis']);self.assertEqual(len(n['risks']),5)
 def test_publish_additive(self):
  a=P.prepare([doc()],[decision(),decision(section='thesis',text='Tóm tắt đã kiểm chứng.',evidence_excerpt=E)],R.ROOT,ASOF)['VRE'];b=P.read_json(R.ROOT/'stock_research/VRE.json');self.assertEqual(a['thesis'][:-1],b['thesis']);self.assertEqual(a['risks'],b['risks']);self.assertEqual(a['targets'][:-1],b['targets'])
 def test_no_automatic_approval(self):
  for change in ({'verified_original':False},{'publication_authorized':False},{'target_vnd':11111},{'sha256':'bad'},{'report_date':'2027-01-01'},{'section':'thesis','text':'fake','evidence_excerpt':'not source'}):
   with self.assertRaises(ValueError):P.prepare([doc()],[decision(**change)],R.ROOT,ASOF)
  with self.assertRaises(ValueError):P.prepare([doc(quality='metadata_only')],[decision()],R.ROOT,ASOF)
 def test_no_double_count(self):
  a=doc(pdf_read=[doc(url=U+'.pdf',sha256='pdf')]);rows=list(L.target_rows([a]));self.assertEqual(len(rows),1);self.assertEqual(rows[0]['evidence_count'],2);self.assertFalse(list(L.target_rows([doc(pdf_read=[doc(target_vnd=42000)])])))
 def test_final_counts_and_archive_queue(self):
  old=doc(symbol='DPG',report_id='old',pdf_read=[doc(url=U+'.pdf',sha256='pdf')]);a=doc(pdf_read=[doc(scoped=False,pages=5),doc(scoped=True,pages=3)]);audit={'sources':[{'source':'ACBS','pdf_read':99}]}
  with tempfile.TemporaryDirectory() as t:
   L.finalize(Path(t),[a],[a,old],audit);self.assertEqual(audit['sources'][0]['pdf_read'],1);self.assertIn('DPG',json.loads((Path(t)/'review_packet.json').read_text())['symbols']);self.assertEqual(len(list(csv.DictReader((Path(t)/'target_review.csv').open(encoding='utf-8-sig')))),2)
 def test_url(self):self.assertEqual(L.safe_url('https://x.vn/báo cáo%20IDC.pdf?a=1&b=x'),'https://x.vn/b%C3%A1o%20c%C3%A1o%20IDC.pdf?a=1&b=x')
 def test_discovery(self):
  for b,i,d in S.SOURCES:
   if b=='MBS':h='<a href="/bid-bcpt-report/">BID – BCPT – Báo cáo</a>'
   else:h='<a href="/bao-cao/16264-x-stock-mbb/">X-Stock | MBB 24,600 +33%: Cập nhật</a>'
   a=S.discover(h.encode(),i,b,d,{'BID','MBB'});self.assertEqual(len(a),1);self.assertEqual(a[0]['quality'],'metadata_only');self.assertIsNone(a[0]['target_vnd']);self.assertFalse(a[0]['scoped'])

class UpcomingEvents(unittest.TestCase):
 def test_verified_seed_and_dates(self):
  from stock_events_v3055 import upcoming
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);d=root/'stock_events';d.mkdir();(d/'VFS.json').write_bytes((R.ROOT/'stock_events/VFS.json').read_bytes())
   a=upcoming('VFS',root,ASOF);self.assertEqual(len(a),2);self.assertEqual(a[0]['start'],date(2026,12,14));self.assertEqual(a[-1]['end'],date(2027,1,5));self.assertFalse(upcoming('VFS',root,date(2027,1,6)));self.assertFalse(upcoming('VRE',root,ASOF))
 def test_no_future_announcement_cancel_or_wrong_symbol(self):
  from stock_events_v3055 import upcoming
  with tempfile.TemporaryDirectory() as t:
   d=Path(t)/'stock_events';d.mkdir();p=d/'VFS.json';raw=json.loads((R.ROOT/'stock_events/VFS.json').read_text());r=raw['events'][0];r2=dict(r,published='2026-12-08',status='cancelled');r3=dict(r,id='later',published='2026-12-10');r4=dict(r,id='wrong',symbol='VRE');r5=dict(r,id='unreviewed',reviewed=False);raw['events']=[r,r2,r3,r4,r5];p.write_text(json.dumps(raw));self.assertFalse(upcoming('VFS',t,ASOF))
 def test_chart_hooks(self):
  import ast
  f=Path(__file__).resolve().parents[1]/'app.py';tree=ast.parse(f.read_text(encoding='utf-8'));stock=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='page_stock');calls=[n for n in ast.walk(stock) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='_upcoming_events_below_chart'];self.assertEqual(len(calls),2);source=ast.get_source_segment(f.read_text(encoding='utf-8'),stock);self.assertIn('if not _events_done:',source);self.assertIn('_events_done=True',source);self.assertIn('events=lambda: None',source)
