import csv
import json
import tempfile
import unittest
from pathlib import Path
from stock_metadata_v3151 import metadata_rows, filter_rows, sector_memberships, UNKNOWN
from stock_flow_ui_v3151 import signed_money, window_net
from watchlist import GROUPS

ROOT=Path(__file__).resolve().parents[1]

class TestDataSync(unittest.TestCase):
    def test_actual_repo_groups_and_universe(self):
        with (ROOT/'data/eod_meta.json').open(encoding='utf-8-sig') as f: day=json.load(f)['latest_date']
        with (ROOT/'data/eod_prices.csv').open(encoding='utf-8-sig',newline='') as f:
            codes=sorted({r['Mã'] for r in csv.DictReader(f)})
        rows=metadata_rows(codes,day,ROOT/'data')
        self.assertEqual(len(rows),len(codes))
        for sector,code in [('Ngân hàng','MBB'),('Thép','HPG'),('Bất động sản','IDC'),('Chứng khoán','SSI')]:
            self.assertIn(code,codes)
            self.assertIn(code,[r['Mã'] for r in filter_rows(rows,sector)])
            self.assertIn(code,GROUPS[sector])
        self.assertGreater(sum(r['Ngành']!=UNKNOWN for r in rows),100)
        self.assertTrue(all(r['Sàn'] in ('HOSE','HNX','UPCOM',UNKNOWN) for r in rows))
        self.assertTrue(all(r['Ngày nguồn sàn']<=day for r in rows if r['Ngày nguồn sàn']))
        print('Repository EOD:',day,'symbols',len(rows),'classified sectors',sum(r['Ngành']!=UNKNOWN for r in rows),'classified exchanges',sum(r['Sàn']!=UNKNOWN for r in rows))
    def test_multiple_and_unknown(self):
        m=sector_memberships([' dpg ','VIC','ZZZ','HPG'])
        self.assertEqual(set(m['DPG']),{'Bất động sản','Xây dựng','Điện'})
        self.assertNotIn('Họ Vingroup',m['VIC'])
        self.assertEqual(m['ZZZ'],(UNKNOWN,))
        self.assertEqual(m['HPG'],('Thép',))
    def test_dated_exchange_and_combined_filters(self):
        with tempfile.TemporaryDirectory() as temp:
            from security_listing import save_catalog
            save_catalog(temp,'2026-12-10',{'MBB':('HOSE','stock'),'IDC':('HNX','stock'),'DPG':('HOSE','stock')})
            save_catalog(temp,'2026-12-16',{'ZZZ':('HOSE','stock')})
            rows=metadata_rows(['MBB','IDC','DPG','ZZZ'],'2026-12-15',temp)
            self.assertEqual([r['Mã'] for r in filter_rows(rows,'Bất động sản','HNX',{'IDC','DPG'})],['IDC'])
            self.assertEqual([r['Mã'] for r in filter_rows(rows,'Điện','HOSE')],['DPG'])
            self.assertEqual([r['Mã'] for r in filter_rows(rows,exchange=UNKNOWN)],['ZZZ'])
            self.assertEqual(filter_rows(rows,watch=set()),[])
            stale=metadata_rows(['MBB'],'2027-01-15',temp)
            self.assertEqual(stale[0]['Sàn'],UNKNOWN)
    def test_conflicting_exchange(self):
        with tempfile.TemporaryDirectory() as temp:
            from security_listing import save_catalog
            save_catalog(temp,'2026-12-10',{'MBB':('HOSE','stock')})
            save_catalog(temp,'2026-12-10',{'MBB':('HNX','stock')},source='SSI_FASTCONNECT_SECURITIES_OBSERVED')
            self.assertEqual(metadata_rows(['MBB'],'2026-12-11',temp)[0]['Sàn'],UNKNOWN)
    def test_flow_missing_zero_and_window(self):
        self.assertIsNone(window_net([1]*9,10))
        self.assertIsNone(window_net([1]*9+[float('nan')],10))
        self.assertEqual(window_net([2]*10+[1]*10,10),10)
        self.assertEqual(window_net([0]*20,20),0)
        self.assertEqual(signed_money(None),'—')
        self.assertEqual(signed_money(0),'+0,00 tỷ')
        self.assertEqual(signed_money(-1234560000000),'-1.234,56 tỷ')
    def test_integration_contracts(self):
        app=(ROOT/'app.py').read_text(encoding='utf-8-sig')
        self.assertIn('sub in ("Biểu đồ", "Dòng tiền", "Thống kê giao dịch")',app)
        self.assertIn('if sub not in ("Thống kê giao dịch", "Dòng tiền"):',app)
        menu=(ROOT/'stock_menu_v315.py').read_text(encoding='utf-8-sig')
        self.assertIn('old.market_table(mode, df, selected, metadata=meta, universe=codes, rank_metric=metric, precomputed=(metrics,benchmark_ok))',menu)
        self.assertIn("st.session_state['min315_flow_view'] = 'Cả hai'",menu)
        for name in ('foreign_stock_tab.py','stock_proprietary_tab.py'):
            self.assertIn('render_grouped(st, q,',(ROOT/name).read_text(encoding='utf-8-sig'))
