import unittest,tempfile,io,json
from pathlib import Path
from datetime import date,timedelta
import pandas as pd
from PIL import Image
from unittest.mock import patch
import morning_note_v1 as m
from test_morning_note_v1b import D,S,C,row
from morning_note_editor_v1h import display_groups,lead_kpi,source_line,cautions
from morning_note_editor_v1d import market_narrative
from morning_note_export_v1b import export,share_text
from morning_note_archive_v1b import eligible
from morning_note_news_v1b import rank
from min_hose_liquidity_v1h3 import parts,one,series,SSI,CAFE,NQS,facts_for

class V1H3(unittest.TestCase):
    def test_same_source_split_real_archive(self):
        f=facts_for(S,1556.94); x={k:v for k,v,_ in f}
        self.assertEqual(x['GT giao dịch HOSE'],'13.802,0 tỷ');self.assertEqual(x['GT khớp lệnh HOSE'],'10.405,0 tỷ');self.assertEqual(x['GT thỏa thuận HOSE'],'3.397,0 tỷ')
        self.assertEqual(x['Tỷ trọng thỏa thuận'],'24,6%');self.assertEqual(x['Khớp lệnh so phiên trước'],'+14,0%')
        self.assertNotIn('Khớp lệnh so TB20',x)
        r=m.market(S,1556.94);self.assertTrue(any(k=='Đối chiếu tổng GTGD' for k,_,_ in r));self.assertIn('70 mã giảm sàn',market_narrative(r));self.assertIn('3.397,0 tỷ',market_narrative(r));self.assertIn('chênh lệch',cautions(D,{},S,r))
        self.assertIn('Người Quan Sát',source_line({},r,{}));self.assertEqual(facts_for(S,999),[])
    def test_reject_scope_units_and_wrong_total(self):
        x=dict(scope='SSI_DAILY_INDEX',matched_value=1000000000,deal_value=0,total_value=1000000000)
        self.assertEqual(parts(x,SSI,100)['deal'],0)
        for bad in ({**x,'scope':'SSI_BOARD_MATCHED'},{**x,'total_value':900000000},{**x,'deal_value':-1},{**x,'matched_value':True}):self.assertIsNone(parts(bad,SSI,100))
        self.assertIsNone(parts(dict(close=101,matched_value=10**10,deal_value=100000,volume=100000),CAFE,100))
    def test_same_provider_baseline_and_no_lookahead(self):
        days=pd.bdate_range('2026-11-01',periods=23);s=pd.Series(100.,index=days)
        r=dict(scope='SSI_DAILY_INDEX',matched_value=10**9,deal_value=0,total_value=10**9)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'data';p.mkdir()
            a=series(s,days[-2],p,ssi=lambda *a:r)
            self.assertEqual(a['matched_pct'],0);self.assertEqual(a['matched_prev_pct'],0);self.assertEqual(a['matched_coverage'],21)
            b=series(s,days[-2],p,ssi=lambda d,day:None if day==days[-3].strftime('%Y-%m-%d') else r)
            self.assertIsNone(b['matched_prev_pct']);self.assertIsNone(b['matched_pct']);self.assertEqual(b['matched_coverage'],20)
    def test_missing_summary_replaced_before_slot_limit(self):
        items=[row('Giá vàng thế giới lao dốc',desc='Một đoạn thiếu...'),row('Phố Wall giảm điểm',desc='Chỉ số Dow Jones giảm điểm cuối phiên.'),row('Fed giữ lãi suất',desc='Fed giữ nguyên lãi suất trong tháng.'),row('USD tăng giá',desc='Chỉ số USD tăng trong phiên giao dịch.')]
        g=rank(items,C,set());self.assertEqual(len(g['world']),3);self.assertNotIn('Giá vàng',[x['title'] for x in g['world']]);self.assertFalse(any('Một đoạn' in x['summary'] for x in g['world']))
    def test_dedup_and_no_placeholders(self):
        g={'world':[dict(title='Giá vàng tăng mạnh',summary='Giá vàng tăng trong phiên giao dịch.'),dict(title='Giá vàng thế giới tăng giá',summary='Giá vàng tăng khi USD suy yếu.'),dict(title='Fed hạ lãi suất',summary='Chưa có tóm tắt đầy đủ.'),dict(title='Phố Wall giảm điểm',summary='Các chỉ số chứng khoán Mỹ giảm điểm.')], 'macro':[], 'company':[]}
        out=display_groups(g);self.assertEqual(len(out['world']),2);self.assertEqual(out['world'][0]['title'],'Phố Wall giảm điểm');self.assertEqual(len(g['world']),4)
        self.assertNotIn('Chưa có tóm tắt đầy đủ',m.render_html(D,{},S,[],g));self.assertNotIn('Chưa có tóm tắt đầy đủ',share_text(D,{},S,[],g,''))
    def test_kpi_preserves_qualifier_and_export(self):
        r=dict(title='BSR: LNTT sơ bộ năm 2026 tăng 375%',summary='Lợi nhuận trước thuế sơ bộ năm 2026 tăng 375% so với cùng kỳ.',source='TEST',url='https://example.org/a',symbol='BSR')
        self.assertEqual(lead_kpi(r),('LNTT +375%','Sơ bộ · 2026'))
        self.assertIsNone(lead_kpi({**r,'title':'PVD','summary':'LNST trước lợi ích cổ đông thiểu số giảm 24%.'}));self.assertIsNone(lead_kpi({'title':'Kịch bản','summary':'Doanh thu tăng 25% nếu thị trường phục hồi.'}))
        groups={'company':[r]};h=m.render_html(D,{},S,[],groups);self.assertIn('LNTT +375%',h);self.assertIn('Sơ bộ · 2026',h)
        png,pdf=export(D,{},S,[],groups,'TEST');self.assertTrue(pdf.startswith(b'%PDF'));self.assertEqual(Image.open(io.BytesIO(png)).width,1440)
    def test_save_gate_no_empty_story(self):
        q={code:dict(price=1556.94,day=str(S),source='TEST') for code,_ in m.LABELS}
        g={k:[dict(title=k,summary='Chưa có tóm tắt đầy đủ.')] for k in ('world','macro','company')}
        self.assertFalse(eligible(D,C,q,S,g,5,5,C))
    def test_public_backfill_cutoff(self):
        from morning_note_editor_v1h import public_backfill
        groups,used=public_backfill({},D,C)
        self.assertTrue(used);self.assertEqual(groups['company'][0]['symbol'],'BSR');self.assertEqual(lead_kpi(groups['company'][0]),('LNTT +375%','Ước tính · 2026'))
        groups,used=public_backfill({},D,C.replace(hour=6,minute=0));self.assertFalse(groups['world'])
        self.assertFalse(public_backfill({},D+timedelta(days=1),C)[1])
    def test_route_and_home_reader(self):
        from investor_final_v3308 import official_market
        s=pd.Series([1573.14,1556.94],index=pd.to_datetime(['2026-12-25','2026-12-28']))
        out=official_market(s,S);self.assertAlmostEqual(out['deal'],3397.01);self.assertAlmostEqual(out['total'],13801.98)
        self.assertIn('return render_page(st, VV.index_daily(raw), latest_date)',(m.ROOT/'app.py').read_text(encoding='utf-8'))

if __name__=='__main__':unittest.main()
