import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch
from morning_note_sources_v1i1 import parse_series,parse_stockbiz,crosschecked,reference,SERIES,STOCKBIZ
from morning_note_v1i import with_foreign
D=date(2026,12,29)
SER='<h1>Mua bán ròng khối ngoại HOSE</h1><p>Đơn vị: tỷ</p><table><tr><th>Chỉ tiêu</th><th>29-12-2026</th><th>28-12-2026</th></tr><tr><td>Mua/bán ròng HOSE</td><td>556,63</td><td>176,89</td></tr></table>'
SB='<table><tr><th>Ngày</th><th>VN-INDEX</th><th>Giá trị NN mua</th><th>Giá trị NN bán</th></tr><tr><td>29/12/2026</td><td>1571,66</td><td>2.323,82 tỷ</td><td>1.767,23 tỷ</td></tr></table>'
class Sources(unittest.TestCase):
    def test_parse_and_date(self):
        self.assertEqual(parse_series(SER,D),Decimal('556.63'));self.assertIsNone(parse_series(SER,date(2026,12,30)))
        self.assertEqual(parse_stockbiz(SB,D),(Decimal('556.59'),Decimal('1571.66')))
    def test_crosscheck(self):
        fetch=lambda u:SER if u==SERIES else SB
        self.assertEqual(crosschecked(D,1571.66,fetch)['net'],556630000000)
        self.assertIsNone(crosschecked(D,1556.94,fetch))
        self.assertIsNone(crosschecked(D,1571.66,lambda u:SER if u==SERIES else SB.replace('1.767,23','1.700,23')))
    def test_reference_no_turnover_or_fake_detail(self):
        row=reference(D,Path('data'));self.assertFalse(row['detail_reconciled']);self.assertNotIn('trade_value',row)
        self.assertIsNone(reference(date(2026,12,30),Path('data')))
        with patch('morning_note_v1i.foreign_exact',return_value=row):
            result=with_foreign([('GT giao dịch HOSE','14.232,0 tỷ','X')],D,Path('data'))
            self.assertEqual(len(result),2);self.assertIn('chưa khớp tổng',result[1][2]);self.assertEqual(result[0][1],'14.232,0 tỷ')
    def test_unknown_units(self):
        self.assertIsNone(parse_stockbiz(SB.replace(' tỷ',' triệu'),D))
    def test_vp_empty_diagnostic(self):
        import morning_note_research_v1f as f
        from morning_note_research_v1e import VPBANKS
        _,health=f.collect(D,fetcher=lambda s,u:'<html></html>')
        item=next(h for h in health if h['source']==VPBANKS)
        self.assertEqual(item['state'],'empty');self.assertEqual(item['listing_mode'],'html');self.assertIn('detail',item)
    def test_browser_only_on_empty_public_listing(self):
        import morning_note_research_v1f as f
        import morning_note_research_v1e as e
        from test_morning_note_v1i_vpbanks import card, D as ISSUE
        from urllib.error import HTTPError
        # The default fetcher identity is required: no hidden browser calls in injected tests.
        def empty(s,u):return '<html></html>'
        with patch.object(e,'get_html',empty),patch('morning_note_sources_v1i1.browser_enabled',return_value=True),patch('morning_note_sources_v1i1.browser_html',return_value=card()) as browser:
            rows,health=f.collect(ISSUE,fetcher=empty)
            self.assertEqual(next(h for h in health if h['source']==e.VPBANKS)['listing_mode'],'public_browser');browser.assert_called_once()
        def blocked(s,u):raise HTTPError(u,403,'blocked',None,None)
        with patch.object(e,'get_html',blocked),patch('morning_note_sources_v1i1.browser_enabled',return_value=True),patch('morning_note_sources_v1i1.browser_html') as browser:
            _,health=f.collect(ISSUE,fetcher=blocked)
            self.assertEqual(next(h for h in health if h['source']==e.VPBANKS)['state'],'blocked');browser.assert_not_called()
    def test_live_disagreement_not_masked(self):
        with patch('morning_note_sources_v1i1.crosschecked',return_value=None):
            self.assertIsNone(reference(D,Path('data'),allow_fetch=True,close=1571.66))
        with patch('morning_note_sources_v1i1.crosschecked',side_effect=OSError('unavailable')):
            self.assertEqual(reference(D,Path('data'),allow_fetch=True,close=1571.66)['net'],556630000000)
