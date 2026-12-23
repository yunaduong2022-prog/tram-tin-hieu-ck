import unittest,tempfile,json,importlib.util
from pathlib import Path
from datetime import datetime
from unittest.mock import patch
import pandas as pd
import investor_compact_v3307 as c
import investor_dashboard_v3303 as d
import investor_refresh_v3307 as refresh
D=pd.bdate_range('2026-11-26',periods=20)
ICS='BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nDTSTART;TZID=America/New_York:20270113T083000\r\nSUMMARY:Consumer Price Index for December 2026\r\nEND:VEVENT\r\nBEGIN:VEVENT\r\nDTSTART:20270317T180000Z\r\nSUMMARY:Producer Price Index\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n'
class Compact(unittest.TestCase):
    def test_zero_quality(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'data/cafef_market_daily';p.mkdir(parents=True)
            f=p/(D[-1].strftime('%Y-%m-%d')+'.json')
            r={'schema':1,'market':'HOSE','date':D[-1].strftime('%Y-%m-%d'),'foreign':dict(source='CafeF GDNuocNgoai',buy=0,sell=0,net=0,trade_value=100,trade_volume=10)}
            f.write_text(json.dumps(r));self.assertIsNone(c.valid_flow(t,D[-1],'foreign'));self.assertIsNone(c.flow_window(D,D[-1],'foreign',t)['today'])
            r['foreign'].update(buy=100,sell=100);f.write_text(json.dumps(r));self.assertEqual(c.valid_flow(t,D[-1],'foreign'),0)
    def test_calendar_timezones(self):
        e=c.parse_bls_ics(ICS);self.assertEqual(len(e),2);self.assertEqual(e[0][0].strftime('%d/%m %H:%M'),'13/01 20:30');self.assertEqual(e[1][0].strftime('%d/%m %H:%M'),'18/03 01:00')
    def test_calendar_groups(self):
        e=c.parse_bls_ics(ICS);now=datetime(2027,1,13,8,tzinfo=c.VN);g=c.calendar_groups(e,now);self.assertEqual([len(x[1]) for x in g],[1,0,1])
    def test_invalid_calendar(self):
        with self.assertRaises(ValueError):c.parse_bls_ics('<html>blocked</html>')
        self.assertFalse(c.parse_bls_ics(ICS.replace('America/New_York','Unknown').replace('20270317T180000Z','20270317T180000')))
    def test_stale_calendar(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'data';p.mkdir();now=datetime(2027,1,1,tzinfo=c.VN)
            (p/'investor_bls_calendar.json').write_text(json.dumps(dict(fetched='2026-12-20T00:00:00+07:00',ics=ICS)))
            self.assertIn('chưa có bản',c.calendar_events(now,t)[1])
            (p/'investor_bls_calendar.json').write_text(json.dumps(dict(fetched='2026-12-31T00:00:00+07:00',ics=ICS)))
            self.assertIn('BLS đồng bộ',c.calendar_events(now,t)[1])
    def test_missing_svg(self):
        q=c.bars_html([(D[0],None),(D[1],0),(D[2],-1)],False);self.assertIn('<circle',q);self.assertEqual(q.count('<rect'),2)
    def test_groups(self):
        q=c.global_groups([dict(symbol='^VIX'),dict(symbol='^DJI')]);self.assertEqual([x[0] for x in q],['Mỹ','Tiền tệ & rủi ro','Hàng hóa']);self.assertEqual(q[0][1][0]['symbol'],'^DJI')
    def test_scope(self):
        s=Path(d.__file__).read_text();self.assertIn("st.container(key='min3304-heatmap',border=False)",s);self.assertNotIn("key='min3304-heatmap',height=420",s);self.assertLess(s.index("head('Thị trường quốc tế"),s.index("head('Bản đồ nhiệt thị trường"));self.assertIn('on_click=open_symbol',s)
    def test_sessions_real_only(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'data';p.mkdir();(p/'index_prices.csv').write_text('Mã,Ngày,Giá đóng cửa\nVNINDEX,2025-01-02,100\nAAA,2025-01-03,10\nVNINDEX,2025-01-06,101\n',encoding='utf8')
            self.assertEqual([str(x) for x in refresh.sessions(Path(t))],['2025-01-02','2025-01-06'])
    @unittest.skipUnless(importlib.util.find_spec('streamlit'),'requires Streamlit')
    def test_ticker_click(self):
        from streamlit.testing.v1 import AppTest
        a=AppTest.from_string('''import pandas as pd
import streamlit as st
import investor_home_v3300 as h
x=pd.bdate_range('2025-01-01',periods=260)
r=pd.DataFrame([{h.CODE:k,h.DAY:day,h.CLOSE:100+i,h.VOL:1000} for i,day in enumerate(x) for k in ['AAA','VNINDEX']])
h.read_index=lambda raw:(raw,'fixture')
with st.container(key='min3300-home'):
 h.render(st,r,['AAA'],x[-1],False,True,lambda a,b:None,lambda code:st.session_state.update(symbol=code),False,index_loader=lambda:r,sector_loader=lambda n:pd.DataFrame({'Ngành':['Cao su'],'% kỳ':[2.0],'RS kỳ':[1.0],'Mã dẫn đầu':['AAA'],'Dẫn sóng':[True]}),compact_heatmap=lambda:st.write('COMPACT_HEATMAP'))
''').run(timeout=60)
        self.assertFalse(a.exception);a.button(key='min3307_stock_0_AAA').click().run(timeout=60);self.assertFalse(a.exception);self.assertEqual(a.session_state['symbol'],'AAA')
if __name__=='__main__':unittest.main()
