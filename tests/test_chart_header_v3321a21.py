"""Regression for long company identities in the real Plotly chart path."""
import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from adaptive_chart_v3192 import adaptive_rebalance
from stock_navigation_v311 import chart_identity
from stock_chart_layout_v312 import rebalance

PVS='Tổng CTCP Dịch vụ Kỹ thuật Dầu khí Việt Nam'

def figure(name=PVS,mobile=False,theme='plotly_dark'):
    from plotly.subplots import make_subplots
    f=make_subplots(rows=2,cols=1,shared_xaxes=True)
    f.add_candlestick(x=[1,2],open=[24,24],high=[25,25],low=[23,23],close=[24,24.45],row=1,col=1)
    f.add_bar(x=[1,2],y=[100,200],name='Khối lượng',row=2,col=1)
    f.update_layout(template=theme,margin=dict(t=50,b=40,l=45,r=45),height=500,meta={'vn_code':'PVS'},xaxis_rangeslider_visible=False)
    chart_identity(rebalance(f,mobile=mobile),'PVS',name,'D','29/12/2026',mobile=mobile,ma_html='MA20(D) 26,54 &nbsp; MA50(D) 28,28')
    before=f.to_dict()['data']
    adaptive_rebalance(f,mobile=mobile,code='PVS',price=24.45,change='▲ +0.45 (+1.88%)',color='#46CC88')
    assert before==f.to_dict()['data']
    return f

class LongHeader(unittest.TestCase):
    def test_pvs_desktop(self):
        for theme in ('plotly_dark','plotly_white'):
            f=figure(theme=theme); a=f.layout.annotations[0]
            self.assertIn('▲ +0.45 (+1.88%)',a.text.split('<br>',1)[0])
            c=next(x for x in f.layout.annotations if x.name=='min3201-company')
            self.assertEqual(c.text,'<b>'+PVS+'</b>');self.assertEqual(c.x,.5)
            self.assertIn('29/12/2026',a.text);self.assertIn('MA50(D) 28,28',a.text)
            self.assertEqual(f.layout.height,690)
    def test_very_long_name_fallback(self):
        f=figure('Công ty '+ 'W'*100)
        self.assertIn('▲ +0.45 (+1.88%)',f.layout.annotations[0].text.split('<br>',1)[0])
        self.assertFalse(any(a.name=='min3201-company' for a in f.layout.annotations))
        self.assertIn('W'*50,f.layout.annotations[0].text)
    def test_mobile_fallback(self):
        f=figure(mobile=True)
        self.assertFalse(any(a.name=='min3201-company' for a in f.layout.annotations))
        self.assertIn('24,45',f.layout.annotations[0].text)
        self.assertEqual(f.layout.height,550)
if __name__=='__main__': unittest.main()
