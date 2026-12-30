import unittest,tempfile,io,sqlite3
from unittest.mock import patch
from pathlib import Path
from datetime import date,datetime
from urllib.error import HTTPError
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject
import morning_note_research_v1f as f
import morning_note_research_v1e as e
from test_morning_note_v1e import ROW,HTML,EMPTY
from test_morning_note_v1b import D,C

PDFROW=dict(source='TCBS Research',title='PLX: Triển vọng ngành dầu khí',url='https://www.tcbs.com.vn/wp-content/uploads/2026/12/test.pdf',report_date='2026-12-28')
def fixture():
    w=PdfWriter(); page=w.add_blank_page(width=600,height=800)
    font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})
    page[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):font})})
    stream=DecodedStreamObject();stream.set_data(b'BT /F1 12 Tf 40 750 Td (PLX: research document with sample financial data for testing) Tj ET')
    page[NameObject('/Contents')]=w._add_object(stream)
    b=io.BytesIO();w.write(b);return b.getvalue()


class V1F(unittest.TestCase):
    def test_pdf_read_and_digest(self):
        r=f.pdf_detail(fixture(),PDFROW);self.assertEqual(r['content_state'],'read');self.assertEqual(r['page_count'],1);self.assertEqual(r['text_pages'],1);self.assertEqual(len(r['document_sha256']),64);self.assertNotIn('published_at',r);self.assertIn('Dầu khí',r['sectors'])
    def test_empty_pdf(self):
        w=PdfWriter();w.add_blank_page(width=100,height=100);b=io.BytesIO();w.write(b);self.assertEqual(f.pdf_detail(b.getvalue(),PDFROW)['content_state'],'needs_ocr')
    def test_wrong_type(self):
        with self.assertRaises(ValueError):f.pdf_detail(b'<html>403</html>',PDFROW)
    def test_fact_page(self):
        facts=f.observations(['PLX: LNST sơ bộ năm 2026 giảm 12% YoY','PLX: Dự báo LNST năm 2027 tăng 20% YoY'], 'TCBS Research',3)
        self.assertEqual(len(facts),1);self.assertEqual(facts[0]['page'],3);self.assertEqual(facts[0]['review_state'],'unreviewed')
        r={**PDFROW,'content_state':'read','document_type':'pdf','published_at':'2026-12-28T18:00:00+07:00','observations':facts}
        self.assertFalse(e.merge_verified(EMPTY,[r],C,{'PLX'})['company']);self.assertEqual(e.eligible_refs([r],D)[0]['observations'][0]['page'],3)
    def test_amount_candidate(self):
        facts=f.observations(['PLX: Doanh thu dự báo năm 2027 đạt 12.345 tỷ đồng','PLX: Dự báo tăng trưởng 99%'], 'TCBS Research',2)
        self.assertEqual(len(facts),1);self.assertIn('dự báo',facts[0]['summary']);self.assertIn('12.345 tỷ đồng',facts[0]['summary'])
    def test_html_nested(self):
        h=HTML.replace('<h1>', '<div><h1>',1).replace('</h1>','</h1><p>28/12/2026</p></div>',1)
        r=e.detail(h,ROW,C);self.assertEqual(len(r['observations']),1)
    def test_local_store_query(self):
        r=f.pdf_detail(fixture(),PDFROW)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'store.sqlite3';f.store(p,[r,r]);self.assertEqual(len(f.query(p,symbol='PLX',sector='Dầu khí',before=D)),1);self.assertEqual(f.query(p,symbol='PVD'),[]);self.assertEqual(f.query(p,before=date(2026,12,28)),[])
    def test_sqlite_connections_closed(self):
        connections=[]
        original_connect=sqlite3.connect
        def connect(*args,**kwargs):
            db=original_connect(*args,**kwargs);connections.append(db);return db
        r={**PDFROW,'observations':[]}
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'store.sqlite3'
            with patch.object(f.sqlite3,'connect',side_effect=connect):
                f.store(p,[r]);self.assertEqual(len(f.query(p)),1)
                # An invalid payload fails inside the transaction; rollback and close are required.
                bad={**r,'url':r['url'].replace('test.pdf','bad.pdf'),'document_sha256':'bad','invalid':object()}
                extra={**r,'url':r['url'].replace('test.pdf','extra.pdf')}
                with self.assertRaises(TypeError):f.store(p,[extra,bad])
                self.assertEqual(len(f.query(p)),1)
                # Query exceptions must also release the connection.
                invalid=Path(td)/'invalid.sqlite3';invalid.touch()
                with self.assertRaises(sqlite3.OperationalError):f.query(invalid)
            self.assertEqual(len(connections),5)
            for db in connections:
                with self.assertRaises(sqlite3.ProgrammingError):db.execute('SELECT 1')
            p.unlink();invalid.unlink()
    def test_collect_pdf_and_failure_isolated(self):
        tcbs=f'<div><h3>{PDFROW["title"]}</h3><span>28/12/2026</span><a href="{PDFROW["url"]}">Xem báo cáo</a></div>'
        def get(source,url):
            if source=='TCBS Research':return tcbs
            if source=='Vietcap':return HTML if url==ROW['url'] else f'<a href="{ROW["url"]}">{ROW["title"]}</a>'
            raise HTTPError(url,404,'not found',None,None)
        rows,health=f.collect(D,get,lambda s,u:fixture());h={x['source']:x for x in health};self.assertEqual(h['TCBS Research']['pdf_read'],1);self.assertEqual(h['Vietcap']['facts_found'],1);self.assertEqual(h['MBS']['detail'],'HTTP 404')
        def blocked(s,u):raise HTTPError(u,403,'blocked',None,None)
        rows,health=f.collect(D,get,blocked);h={x['source']:x for x in health};self.assertEqual(h['TCBS Research']['detail_status'][0]['state'],'blocked');self.assertEqual(h['Vietcap']['detail_read'],1)
if __name__=='__main__':unittest.main()
