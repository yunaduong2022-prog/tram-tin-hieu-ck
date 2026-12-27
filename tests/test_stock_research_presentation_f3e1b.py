import ast, unittest
from pathlib import Path
from unittest.mock import patch
import pandas as pd
import stock_research_presentation_v3318f3e1b as P
from stock_company_research_v312 import idc_profile
ROOT=Path(__file__).resolve().parents[1]

def fixture():
    days=pd.date_range('2026-11-26',periods=20,freq='B')
    d=pd.DataFrame({'Mã':'IDC','Ngày':days,'Giá đóng cửa':34.,'Giá thấp nhất':32.,'Giá cao nhất':36.,'MA20':35.,'MA50':36.})
    return d,{'D':d,'W':d.tail(1),'M':d.tail(1)}

def official():
    return {'source':'IDICO','published':'2026-11-11','url':'https://example.org','text':'14 khu công nghiệp hơn 4.500 ha khoảng 63% doanh thu thuần 9 tháng đầu năm 2026 khoảng 1.400 ha 2027–2030'}

class Fake:
    def __init__(self):self.out=[]
    def html(self,s):self.out.append(s)

class Presentation(unittest.TestCase):
    def test_history(self):
        d,f=fixture(); c=P.historical_context(f,'IDC',d,'2026-12-25')
        self.assertEqual(c['price'],34);self.assertEqual(c['low'],32);self.assertEqual(c['high'],36)
        self.assertIn('P < MA20(D) 35.00',c['notes']['Ngắn hạn']);self.assertIn('MA20/50(M)',c['notes']['Dài hạn'])
        for dark in (True,False):
            html=P.history_html(c,dark);self.assertIn('tham chiếu lịch sử',html);self.assertIn('Không phát sinh điểm TA',html);self.assertIn('P &lt;',html)
    def test_missing(self):
        d,f=fixture();c=P.historical_context({},'IDC',d.tail(3),'2026-12-25')
        self.assertIsNone(c['low']);self.assertIn('Chưa đủ',c['notes']['Ngắn hạn']);self.assertIn('Chưa đủ 20',P.history_html(c))
    def test_future_and_duplicate(self):
        d,f=fixture();self.assertIsNone(P.historical_context(f,'IDC',d,'2026-11-01'))
        self.assertIsNone(P.historical_context(f,'IDC',pd.concat([d,d.tail(1)]),'2026-12-25'))
    def test_mismatched_date_and_symbol(self):
        d,f=fixture();f['D']=d.iloc[:-1];f['W']=d.assign(Mã='PHR')
        c=P.historical_context(f,'IDC',d,'2026-12-25');self.assertIn('Chưa đủ',c['notes']['Ngắn hạn']);self.assertIn('Chưa đủ',c['notes']['Trung hạn'])
    def test_zero_and_invalid_range(self):
        d,f=fixture();d.loc[d.index[-1],'Giá thấp nhất']=0
        self.assertIsNone(P.historical_context(f,'IDC',d,'2026-12-25')['low']);d.loc[d.index[-1],'Giá đóng cửa']=0
        self.assertIsNone(P.historical_context(f,'IDC',d,'2026-12-25'))
    def test_business_themes(self):
        for dark in (True,False):
            s=P.business_html(idc_profile(official()),dark)
            for x in ('63%','37%','4.500 ha','1.400 ha','Chưa xác minh','2026-11-11','Kế hoạch quỹ đất không phải diện tích đã khai thác','@media'):self.assertIn(x,s)
    def test_source_gate(self):
        st=Fake();self.assertFalse(P.render_business(st,'PHR',official(),True));self.assertFalse(P.render_business(st,'IDC',dict(official(),published='2026-11-12'),True));self.assertFalse(st.out)
        self.assertTrue(P.render_business(st,'IDC',official(),True));self.assertEqual(len(st.out),1)
    def test_route(self):
        a=(ROOT/'app.py').read_text(encoding='utf-8-sig');ast.parse(a)
        start=a.index('    # Allow the full EOD inventory in charts.');end=a.index('    A = {t: analyze_cached',start);s=a[start:end]
        self.assertIn('if _layout_pilot and not mobile:',s);self.assertIn('DT.inject(code, tf)',s);self.assertIn('historical_context(frames, code, E.clean_raw(base), latest_date)',s);self.assertIn('không hiển thị khuyến nghị/backtest',s);self.assertNotIn('E.backtest',s)
        b=(ROOT/'stock_onepage_v3060.py').read_text(encoding='utf-8-sig');self.assertIn('if not _business_rendered and (not navigation or not render_profile',b)

if __name__=='__main__':unittest.main()
