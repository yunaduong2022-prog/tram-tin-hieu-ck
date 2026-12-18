import unittest,ast,json
from pathlib import Path
from datetime import datetime
from tempfile import TemporaryDirectory
from research_refinement_v3185 import broker_gap_html,missing_flow_dates,news_heading
from news_sources_v3185 import matches,validated_export,enrich,render_article,SEED,filter_articles
from stock_news_v3184 import VN
from stock_research_unified_v3172 import load_parts
ROOT=Path(__file__).resolve().parents[1]
NOW=datetime(2026,12,18,16,0,tzinfo=VN)
class Refinement(unittest.TestCase):
    def test_broker(self):
        old=load_parts()[1]['broker'];new=broker_gap_html(old,28150,'2026-12-18')
        for x in ('+23,4%','+31,8%','28.150','18/12/2026','1.947','34.750','37.100','MUA'):self.assertIn(x,new)
        self.assertNotIn('+25,9%',new);self.assertNotIn('+34,4%',new)
        for p,d in [(None,None),(0,'2026-12-18'),(28150,'2026-12-15'),(float('nan'),'2026-12-18')]:
            h=broker_gap_html(old,p,d);self.assertIn('Chưa có giá EOD',h);self.assertNotIn('+25,9%',h)
    def test_seed(self):
        rows,stamp=validated_export(SEED,'PHR',NOW);self.assertEqual(len(rows),7);self.assertEqual(len(enrich(rows,7,NOW)),2);self.assertEqual(len(enrich(rows,30,NOW)),7)
        self.assertTrue(all(r['snapshot'] for r in rows));self.assertIn('lưu trữ',render_article(enrich(rows,7,NOW)[0]))
        with self.assertRaises(ValueError):validated_export(SEED,'IDC',NOW)
    def test_curated_news(self):
        rows,_=validated_export(SEED,'PHR',NOW)
        rows=enrich(rows,30,NOW)
        self.assertEqual(len(filter_articles(rows,'Tin chính')),5)
        self.assertEqual(len(filter_articles(rows,'Tin gián tiếp')),2)
        self.assertTrue(all(r['desc'] for r in rows))
        self.assertFalse(any('Marketing PNJ' in r['title'] for r in rows))
        self.assertEqual(filter_articles([{'category':'Chưa phân loại'}],'Tin chính'),[])
        self.assertIn('noopener noreferrer',render_article(rows[0]))
        self.assertIn('min3186-news-card',render_article(rows[0]))
    def test_matching(self):
        self.assertTrue(matches({'title':'Cao su Phuoc Hoa dự án'},'PHR','CTCP Cao su Phước Hòa'))
        self.assertTrue(matches({'title':'PHR tăng'},'PHR','Cao su Phước Hòa'))
        self.assertFalse(matches({'title':'HPRX tăng'},'PHR','Cao su Phước Hòa'))
        self.assertFalse(matches({'title':'CEO công ty khác'},'CEO','Tập đoàn C.E.O'))
    def test_missing(self):
        self.assertEqual(missing_flow_dates({'dates':[NOW,NOW],'rows':[None,{}]}),['18/12/2026'])
    def test_title(self):
        self.assertIn('#153574',news_heading(False));self.assertIn('#20594F',news_heading(True));self.assertIn('color:#fff',news_heading(True))
    def test_order(self):
        s=(ROOT/'stock_research_unified_v3172.py').read_text(encoding='utf8');self.assertLess(s.index("anchor(st,'broker')"),s.index('if events is not None:events()'));self.assertLess(s.index('if events is not None:events()'),s.index("anchor(st,'thesis')"));self.assertIn("'risk':'07'",s)
    def test_invalid_export(self):
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/'PHR.json';p.write_text(json.dumps({'symbol':'PHR','retrieved_at':NOW.isoformat(),'items':[{'title':'bad','date':NOW.isoformat(),'link':'javascript:bad'}]}));self.assertEqual(validated_export(p,'PHR',NOW)[0],[])
if __name__=='__main__':unittest.main()
