import unittest
from decimal import Decimal
from pathlib import Path
from stock_research_professional_v3171 import *
from stock_research_unified_v317 import load_parts, render, render_summary, PEERS
from stock_master_v3154 import resolve_caps
from test_research_v317 import Fake, Scan

class Professional(unittest.TestCase):
    def test_financial_aggregations(self):
        _,p,_,_=load_parts();r=quarter_rows(p['earnings'])
        self.assertEqual(len(r),8)
        self.assertEqual(periods(r,'Năm'),[('2025',Decimal('1795.0'),Decimal('478.3'))])
        self.assertEqual(periods(r,'TTM')[-1],('Q3/26',Decimal('2031.1'),Decimal('1102.2')))
        self.assertEqual(len(periods(r,'TTM')),5)
        for m in ('Quý','Năm','TTM'):
            h=earnings_chart(p['earnings'],m);self.assertIn('class="vchart"',h);self.assertNotIn('class="phr-bar-row"',h);self.assertIn('tiến độ kế hoạch',h)
    def test_official_cap(self):
        self.assertAlmostEqual(official_cap(27600,'2026-12-16'),6731.5792524)
        self.assertIsNone(official_cap(27600,'2026-11-01'))
        self.assertIsNone(official_cap(float('nan'),'2026-12-16'))
        sh=[{'Mã':'PHR','Số CP lưu hành':135500000,'Cập nhật':'tay'},{'Mã':'IDC','Số CP lưu hành':300000000,'Cập nhật':'tay'}]
        r=resolve_caps({'PHR':27.6,'IDC':20},'2026-12-16',shares=sh)
        self.assertEqual(r['PHR']['shares'],SHARES);self.assertAlmostEqual(r['PHR']['cap'],6731.5792524);self.assertEqual(r['IDC']['cap'],6000)
        self.assertEqual(resolve_caps({'PHR':27.6},'2026-11-01',shares=sh)['PHR']['shares'],135500000)
        self.assertEqual(resolve_caps({'PHR':27.6},'2026-12-18',shares=sh)['PHR']['shares'],SHARES)
        new=[{'Mã':'PHR','Số CP lưu hành':250000000,'Cập nhật':'2026-12-18'}]
        self.assertEqual(resolve_caps({'PHR':27.6},'2026-12-18',shares=new)['PHR']['shares'],250000000)
    def test_peer_scope(self):
        r=peer_rows([{'Mã':'DRC','P/E':10},{'Mã':'DPR','P/E':9},{'Mã':'PHR','P/E':8.44}],PEERS)
        self.assertEqual([x['Mã'] for x in r],['PHR','DPR']);self.assertNotIn('ROE',r[0]);self.assertEqual(r[0]['P/E'],8.44)
        self.assertIn('ROE',peer_rows([{'Mã':'PHR','ROE':0}],PEERS)[0])
    def test_snapshot_provenance(self):
        _,p,s,_=load_parts();self.assertIn('HOSE/VSDC',summary_html(s));self.assertIn('WiData',summary_html(s));self.assertIn('3.550 tỷ',project_tracker(p['business']));self.assertIn('Chưa có dữ liệu',broker_chart(p['broker']));self.assertIn('474,7',cash_history(p['cash']))
    def test_summary_single_and_non_phr(self):
        st=Fake();self.assertFalse(render_summary(st,'IDC'));self.assertEqual(st.parts,[])
        self.assertTrue(render_summary(st,'PHR'));self.assertTrue(render(st,'PHR',{},None,27600,'2026-12-16','',show_summary=False))
        scan=Scan();scan.feed(''.join(st.parts));self.assertEqual(scan.ids.count('phr-snapshot-top'),1)
    def test_actual_app(self):
        app=(Path(__file__).resolve().parents[1]/'app.py').read_text(encoding='utf-8-sig');self.assertEqual(app.count('_render_phr_summary(st,code)'),1);self.assertIn('show_summary=False, interactive=True',app);self.assertLess(app.index('_render_phr_summary(st,code)'),app.index('_render_phr_unified(st, code, WL.GROUPS'))
