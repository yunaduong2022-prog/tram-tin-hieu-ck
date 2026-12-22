import unittest, importlib.util, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from chart_toolbar_v3193 import quote_html
from adaptive_chart_v3192 import adaptive_rebalance
from chart_workspace_v3194 import overlay_safe


def example(mobile=False,n=2,theme='plotly_white',price=27.35,color='#ed3444'):
    from plotly.subplots import make_subplots
    from stock_navigation_v311 import chart_identity
    from stock_chart_layout_v312 import rebalance
    f=make_subplots(rows=n,cols=1,shared_xaxes=True)
    f.add_candlestick(x=[1,2],open=[27,28],high=[29,29],low=[26,26],close=[28,27.35],row=1,col=1)
    f.add_bar(x=[1,2],y=[100,200],name='Khối lượng',row=2,col=1)
    for i in range(3,n+1):f.add_scatter(x=[1,2],y=[30,40],row=i,col=1,name='RSI' if i==3 else 'MACD')
    f.update_layout(template=theme,margin=dict(t=50,b=40,l=45,r=45),height=500,meta={'vn_code':'PHR'},xaxis_rangeslider_visible=False)
    chart_identity(rebalance(f,mobile=mobile),'PHR','CTCP Cao su Phước Hòa','D','21/12/2026',mobile=mobile,ma_html='MA20(D) 27,76 &nbsp; MA20(W) 30,77 &nbsp; MA50(D) 29,50')
    before=f.to_dict()['data'];old=f.layout.annotations[0].text
    adaptive_rebalance(f,mobile=mobile,code='PHR',price=price,change='▼ -0.80 (-2.84%)',color=color)
    assert before==f.to_dict()['data']
    return f,old

class HeaderTests(unittest.TestCase):
    def test_fallback(self):
        h=quote_html('PHR','Cao su',27.35,change='-2.84%',color='#ed3444');self.assertIn('font-size:32px',h);self.assertIn('font-size:24px',h);self.assertIn('27,35',h);self.assertIn('font-size:14px',h)
        self.assertNotIn('wrong',quote_html('PHR','Cao su',float('nan'),change='wrong'))
    @unittest.skipUnless(importlib.util.find_spec('plotly'),'requires Plotly')
    def test_size_data_and_panes(self):
        for mobile in (False,True):
            for theme in ('plotly_white','plotly_dark'):
                heights=[];domains=[]
                for n in (2,3,4):
                    f,old=example(mobile,n,theme);a=f.layout.annotations[0];txt=a.text
                    self.assertIn(f'font-size:{a.font.size+(16 if mobile else 18)}px',txt);self.assertIn('27,35',txt);self.assertIn('color:#ed3444',txt)
                    self.assertTrue(txt.endswith(old.split('</b><br>',1)[1]));self.assertIn('CTCP Cao su Phước Hòa',' '.join(str(z.text) for z in f.layout.annotations))
                    self.assertEqual(f.layout.meta['vn_code'],'PHR');self.assertEqual(overlay_safe(f,mobile=mobile),not mobile)
                    heights.append(f.layout.height);domains.append(f.layout.yaxis.domain[1]-f.layout.yaxis.domain[0])
                self.assertEqual(len(set(heights)),1);self.assertGreater(domains[0],domains[1]);self.assertGreater(domains[1],domains[2])
    @unittest.skipUnless(importlib.util.find_spec('plotly'),'requires Plotly')
    def test_missing_price(self):
        f,old=example(price=None);self.assertEqual(f.layout.annotations[0].text,old)
if __name__=='__main__':unittest.main()
