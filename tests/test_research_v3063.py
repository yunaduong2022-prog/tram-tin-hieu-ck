import csv,sys,tempfile,unittest,zipfile,importlib.util
from pathlib import Path
from datetime import date
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import stock_financial_history_v3063 as F
import stock_peer_ui_v3063 as P
import stock_peer_fa_v3061 as E
from stock_profile_ui_v3062 import sections
from import_financial_history_v3063 import import_zip
ASOF=date(2026,12,10)
class FinancialHistory(unittest.TestCase):
    def test_idc_exact(self):
        rows=F.quarters('IDC',asof=ASOF);self.assertEqual(len(rows),8)
        self.assertEqual(rows[-1]['revenue_vnd'],2075575029891.0);self.assertEqual(rows[-1]['parent_profit_vnd'],492839952222.0)
        self.assertAlmostEqual(sum(r['revenue_vnd'] for r in rows[-4:])/1e9,7991.727162,places=5)
        self.assertAlmostEqual(sum(r['profit_vnd'] for r in rows[-4:])/1e9,2081.611031,places=5)
        self.assertEqual(rows[0]['period'],'2024-Q4')
    def test_cutoff(self):
        self.assertNotIn('2026-Q3',[r['period'] for r in F.quarters('IDC',asof=date(2026,10,28))]);self.assertFalse(F.quarters('MBB',asof=ASOF));self.assertEqual(F.window(ASOF)[-1],'2026-Q3')
    def test_coverage(self):
        with (ROOT/'data'/F.FOLDER/'quarterly.csv').open(encoding='utf8') as f:codes={r['ticker'] for r in csv.DictReader(f)}
        self.assertEqual(len(codes),117);self.assertEqual(sum(sum(r['revenue_vnd'] is not None and r['parent_profit_vnd'] is not None for r in F.quarters(c,asof=ASOF))==8 for c in codes),107)
    def test_source_separation(self):
        rows=F.valuations('IDC',asof=ASOF);self.assertEqual(len(rows),12);self.assertEqual(rows[-1]['period'],'2026-Q3');self.assertIsNone(rows[-1]['pe_ssi']);self.assertAlmostEqual(rows[-1]['pe_vietcap'],8.154915,places=5)
    def test_manual_profile(self):
        s=sections('## Tổng quan doanh nghiệp\nCông ty\n## Luận điểm đầu tư\nA\n## Rủi ro\nB\n## Kịch bản nói\nNội bộ');self.assertEqual(s['profile'],'Công ty');self.assertEqual(s['thesis'],'A');self.assertEqual(s['risks'],'B');self.assertNotIn('Nội bộ',str(s))
    def test_manual_target_validation(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'stock_manual_targets_v3063';p.mkdir();(p/'IDC.csv').write_text('broker,date,rating,target_vnd,url\nA,2026-12-01,Mua,45000,https://example.com/a\nB,2026-12-11,Mua,45000,https://example.com/b\nC,2026-12-01,Mua,-1,https://example.com/c\nD,2026-12-01,Mua,10,http://example.com/d\n',encoding='utf8')
            rows=F.manual_targets('IDC',t,ASOF);self.assertEqual(len(rows),1);self.assertEqual(rows[0]['target_vnd'],45000);self.assertIn('thủ công',rows[0]['source'])
    def test_importer(self):
        with tempfile.TemporaryDirectory() as t:
            z=Path(t)/'financials.zip';out=Path(t)/'stage'
            with zipfile.ZipFile(z,'w') as f:
                f.writestr('README.md','Values are reported in VND\n`isa3` | Doanh thu thuần\n`isa22` | Lợi nhuận của Cổ đông của Công ty mẹ\npe_ssi, pe_vietcap, pb_ssi, pb_vietcap')
                f.writestr('Income Statement.csv','ticker,period_kind,year,quarter,public_date,isa3,isa22,isa20\nIDC,QUARTER,2026,3,2026-10-29,100,0,1\n')
                f.writestr('Stock Metrics History.csv','ticker,year_report,quarter_report,period_date,pe_ssi,pe_vietcap,pb_ssi,pb_vietcap\nIDC,2026,3,,,8,,2\n')
            d=import_zip(z,out);self.assertEqual(d['files']['quarterly.csv']['rows'],1);self.assertIn('100,0,1',(out/'quarterly.csv').read_text());self.assertRaises(ValueError,import_zip,z,out)
    def test_missing_and_conflict(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/F.FOLDER;p.mkdir();(p/'quarterly.csv').write_text('ticker,period_kind,year,quarter,public_date,isa3,isa22,isa20\nIDC,QUARTER,2026,1,2026-05-01,1,0,0\nIDC,QUARTER,2026,2,,3,4,5\nIDC,QUARTER,2026,3,2026-10-29,3,4,5\nIDC,QUARTER,2026,3,2026-10-29,4,5,6\n',encoding='utf8');rows=F.quarters('IDC',t,ASOF);self.assertEqual(len(rows),1);self.assertEqual(rows[0]['parent_profit_vnd'],0)
    @unittest.skipUnless(importlib.util.find_spec("pandas"),"pandas not installed")
    def test_peer_subset_and_scores(self):
        name,label,m,u=E.engine_for('IDC');r,basis=E.result_set(name,m,'IDC',u);label,sub=P.subgroup('IDC',name);sel={s:x for s,x in r.items() if s in sub}
        self.assertIn('IDC',sel);self.assertNotIn('VHM',sel);self.assertNotIn('SIP',sel);self.assertEqual(sel['IDC']['score'],r['IDC']['score']);self.assertEqual(P.subgroup('KDH',name)[1],frozenset())
        a,b=E.records(sel,m.WEIGHTS,{},'IDC');self.assertEqual(b[0]['Điểm FA'],r['IDC']['score']);self.assertEqual(set(P.median_row(a,['Mã','ROE'])),{'Mã','ROE'})
    def test_median_and_colors(self):
        self.assertEqual(P.median_row([{'Mã':'A','x':None,'y':0},{'Mã':'B','x':2,'y':10}],['Mã','x','y']),{'Mã':'Trung vị','x':2,'y':5})
        self.assertEqual(P.score_color(None,10),'');self.assertEqual(P.score_color(5,10),'');self.assertIn('#54bf99',P.score_color(8,10));self.assertIn('#e27d86',P.score_color(0,10));self.assertEqual(P.score_color(11,10),'')
    def test_peer_ui_uses_full_scores(self):
        results={'A':dict(v={'roe':20,'debt':1},points={'roe':8,'debt':3},score=11,coverage=15)}
        weights={'roe':10,'debt':5};mapping=P.value_mapping(results,weights,{},'A',E.records)
        self.assertEqual(mapping['roe'],('roe /10',10));self.assertEqual(mapping['debt'],('debt /5',5))
        self.assertIn('Điểm FA',P.compact_columns(E.records(results,weights,{},'A')[0],'test'))
if __name__=='__main__':unittest.main()
