import copy, io, json, sys, tempfile, unittest
from datetime import date
from pathlib import Path
from urllib.error import HTTPError
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import research_search_v30561 as S
import research_data_v301 as R
import research_ui_v30552 as U
import research_context_v30551 as C
import client_presentation_v30553 as P
import research_publish_v3055 as A
from watchlist import GROUPS
DAY=date(2026,12,9)
URL='https://acbs.com.vn/trung-tam-phan-tich/chi-tiet/gvr'
HTML=b'<h1>GVR - Cap nhat</h1><p>01/12/2026</p><p>GVR revenue and profit</p><h2>Bao cao lien quan</h2>'

def search_response(url=URL):
    return {'status':'completed','output':[{'type':'web_search_call','status':'completed'},{'type':'message','content':[{'type':'output_text','text':'document','annotations':[{'type':'url_citation','url':url,'title':'GVR report'}]}]}]}

def document(code='GVR'):
    return dict(symbol=code,broker='ACBS',url=URL,report_date='2026-12-01',scoped=True,quality='candidate',sha256='1'*64,report_id='r1',evidence=[dict(excerpt=f'{code} doanh thu tăng 10% trong quý 3 năm 2026.',topics=['KQKD'],truncated=False)],target_vnd=32200,target_evidence=['Giá mục tiêu 32.200 đồng'],pdf_read=[])

class SearchResearch(unittest.TestCase):
    def test_query_lenses(self):
        rubber=S.queries('GVR','Cao su Việt Nam',DAY)[0]
        bank=S.queries('MBB','Ngân hàng Quân đội',DAY)[0]
        self.assertIn('đền bù',rubber[1]);self.assertIn('NIM',bank[1]);self.assertTrue(all('GVR' in q for q in rubber))
        self.assertIn('giá mục tiêu',rubber[3]);self.assertNotEqual(rubber,bank)
    def test_url_guard(self):
        for url in ('http://acbs.com.vn/x','https://acbs.com.vn.evil.com/x','https://evil@acbs.com.vn/x','https://127.0.0.1/x','https://acbs.com.vn:8080/x','javascript:alert(1)'):
            self.assertIsNone(S.domain_for(url))
        self.assertEqual(S.domain_for(URL),'acbs.com.vn')
        self.assertEqual(S.canonical(URL+'#page=3'),URL)
    def test_search_only_cited_allowed(self):
        data=search_response();data['output'][1]['content'][0]['annotations'] += [{'type':'url_citation','url':'https://evil.com/x','title':'bad'},{'type':'url_citation','url':URL+'#page=1','title':'same'}]
        def send(body):
            self.assertEqual(body['tools'][0]['type'],'web_search');self.assertFalse(body['store']);self.assertEqual(body['max_tool_calls'],5);return data
        links,qs,_=S.search('GVR','Cao su',DAY,'model',send)
        self.assertEqual([d['url'] for d in links],[URL]);self.assertEqual(len(qs),4)
        with self.assertRaises(ValueError):S.search('GVR','x',DAY,'m',lambda b:{'status':'completed','output':[]})
    def test_draft_validation(self):
        rows=S.evidence_rows('GVR',[document()],DAY);self.assertEqual(len(rows),1)
        x=dict(side='thesis',topic='KQKD',text='Doanh thu tăng 10%.',kind='reported',period='Q3/2026',evidence_ids=[rows[0]['id']])
        out=S.validate_draft({'items':[x,x]},rows);self.assertEqual(len(out),1);self.assertFalse(out[0]['numeric_review']);self.assertEqual(S.validate_draft({'items':[dict(x,text='Doanh thu tăng 999%.')]},rows)[0]['numeric_review'],['999']);self.assertFalse(out[0]['reviewed']);self.assertEqual(out[0]['sources'][0]['url'],URL)
        for bad in (dict(x,evidence_ids=['invented']),dict(x,side='buy'),dict(x,period=''),dict(x,reviewed=True)):
            with self.assertRaises(ValueError):S.validate_draft({'items':[bad]},rows)
    def test_evidence_gate(self):
        cases=[document('FPT'),dict(document(),scoped=False),dict(document(),quality='quarantined'),dict(document(),report_date='2027-01-01'),dict(document(),report_date='2020-01-01'),dict(document(),url='https://evil.com'),dict(document(),evidence=[{'excerpt':'This is a truncated source for GVR','truncated':True}])]
        self.assertFalse(S.evidence_rows('GVR',cases,DAY))
    def test_rotation(self):
        codes={'AAA':'a','GVR':'g','FPT':'f'};prior={'AAA':{'last_attempt':DAY.isoformat()},'FPT':{'last_attempt':'2026-11-01'}}
        self.assertEqual(S.choose(codes,prior,[],2,DAY),['GVR','FPT']);self.assertEqual(S.choose(codes,prior,['AAA'],1,DAY,True),['AAA']);self.assertFalse(S.choose(codes,prior,['AAA'],1,DAY))
        self.assertEqual(S.choose(codes,{'AAA':{'last_attempt':'2026-12-08'}},['AAA'],1,DAY,fresh={'AAA':'2026-12-09'}),['AAA'])
        with self.assertRaises(ValueError):S.choose(codes,prior,[],9,DAY)
        with self.assertRaises(ValueError):S.choose(codes,prior,['BAD'],1,DAY)
    def test_plan_no_calls_and_no_live_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'stage';r=S.run(R.ROOT,out,selected=['GVR'],asof=DAY,send=lambda x:self.fail('unexpected API'))
            self.assertEqual(r['api_requests'],0);self.assertTrue((out/'plan.json').is_file());self.assertFalse((out/'state.json').exists())
            with self.assertRaises(ValueError):S.run(R.ROOT,R.ROOT/'search_output',selected=['GVR'],asof=DAY)
    def test_mock_live_and_review_template(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'stage';docs=[document()];row=S.evidence_rows('GVR',docs,DAY)[0]
            def send(b):
                if b.get('tools'):return search_response()
                self.assertNotIn('tools',b);self.assertIn(row['id'],b['input']);x=dict(side='thesis',topic='Tăng trưởng',text='Doanh thu tăng 10% trong quý 3/2026.',kind='reported',period='Q3/2026',evidence_ids=[row['id']]);return {'status':'completed','output':[{'type':'message','content':[{'type':'output_text','text':json.dumps({'items':[x]})}]}]}
            # No internet; simulate original fetched evidence, then run actual orchestration.
            with patch.object(S,'inspect',return_value=(docs,[])):
                audit=S.run(R.ROOT,out,selected=['GVR'],limit=1,live=True,model='model',send=send,asof=DAY)
            self.assertEqual(audit['api_requests'],2);self.assertEqual(audit['published'],0);self.assertEqual(audit['results'][0]['items'],1)
            decisions=json.loads((out/'review_decisions.template.json').read_text());self.assertEqual(len(decisions),2);self.assertTrue(all(not x['publication_authorized'] for x in decisions))
            arch=json.loads((out/'search_archive.json').read_text());self.assertEqual(len(arch),1)
            with self.assertRaises(ValueError):A.prepare(arch,decisions,R.ROOT,DAY)
            # Explicit human verification makes the existing staging path compatible, not automatic.
            chosen=dict(decisions[0],reviewer='human',verified_original=True,publication_authorized=True)
            staged=A.prepare(arch,[chosen],R.ROOT,DAY);self.assertTrue(staged['GVR']['thesis'][0]['reviewed'])
            self.assertIn(URL,(out/'review.md').read_text());state=S.read_prior(out/'state.json');self.assertTrue(state['GVR']['latest']['items'])
            with patch.object(S,'inspect',return_value=([],[])):
                second=S.run(R.ROOT,Path(tmp)/'next',prior=state,selected=['GVR'],live=True,force=True,model='model',send=lambda b:search_response(),asof=DAY)
            latest=S.read_prior(Path(tmp)/'next/state.json')['GVR']['latest'];self.assertTrue(latest['items']);self.assertEqual(second['results'][0]['status'],'insufficient_evidence')
    def test_fetch_failure_and_auth_stop(self):
        with tempfile.TemporaryDirectory() as tmp:
            docs,errors=S.inspect('GVR',[{'url':URL,'title':'GVR'}],{'GVR'},DAY,fetch=lambda *x:(_ for _ in ()).throw(ValueError('robots denied')))
            self.assertFalse(docs);self.assertEqual(len(errors),1)
            def send(b):raise HTTPError('https://api.openai.com/v1/responses',429,'limit',None,None)
            a=S.run(R.ROOT,Path(tmp)/'stage',selected=['GVR','MBB'],limit=2,live=True,model='m',send=send,asof=DAY)
            self.assertEqual(a['api_requests'],1);self.assertEqual(a['results'][0]['error_type'],'HTTPError')
    def test_collector_reuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            def send(b):
                if b.get('tools'):return search_response()
                data=json.loads(b['input']);self.assertEqual(len(data['evidence']),1)
                row=data['evidence'][0];x=dict(side='thesis',topic='KQKD',text='Doanh thu tăng 10%.',kind='reported',period='Q3/2026',evidence_ids=[row['id']]);return {'status':'completed','output':[{'type':'message','content':[{'type':'output_text','text':json.dumps({'items':[x]})}]}]}
            with patch.object(S,'inspect',return_value=([],[])):
                a=S.run(R.ROOT,Path(tmp)/'stage',selected=['GVR'],live=True,model='m',send=send,asof=DAY,archive=[document(),dict(document(),symbol='FPT')])
            self.assertEqual(a['results'][0]['documents'],1);self.assertEqual(a['results'][0]['items'],1)
    def test_gvr_source_expansion_and_chart(self):
        notes,_=A.saved_notes('GVR',R.ROOT,DAY);m=U.build('GVR',GROUPS,notes,R.ROOT,DAY,client=True)
        self.assertEqual(len(m['public']),11);self.assertGreaterEqual(len(m['sections']['thesis']),7);self.assertGreaterEqual(len(m['sections']['risks']),4)
        self.assertEqual(m['growth']['values']['Q3/26'],75.9);self.assertEqual(m['growth']['period'],'Q2/26')
        raw=next(b for b in C.facts('GVR',R.ROOT,DAY) if b['source']=='lnst_quy.csv');self.assertNotIn('Q3/26',raw['values'])
        self.assertIn('TCBS (11/11/2026)',P.source_footer(m,notes));self.assertIn('ACBS (17/06/2026)',P.source_footer(m,notes))
        new=next(x for x in m['public'] if 'quarter_growth' in x);bad=copy.deepcopy(new);bad['quarter_growth']['value']=999;self.assertFalse(P.public_allowed('GVR',bad))
        bad=copy.deepcopy(new);bad['topic']='wrong';self.assertFalse(P.public_allowed('GVR',bad))
        self.assertFalse(P.public_allowed('FPT',new))
        ex=P.research_export_model(m,notes,'GVR',DAY);self.assertIn(('Q3/26',75.9),ex['growth']);self.assertFalse(any('chưa duyệt' in str(x) for x in ex['sections']))
    def test_png_expanded(self):
        try:from PIL import Image
        except ImportError:self.skipTest('Pillow not installed')
        n,_=A.saved_notes('GVR',R.ROOT,DAY);m=U.build('GVR',GROUPS,n,R.ROOT,DAY,client=True);b=P.png(P.research_export_model(m,n,'GVR',DAY));img=Image.open(io.BytesIO(b));self.assertEqual(img.width,1200);img.verify()

if __name__=='__main__':unittest.main()
