import sys,unittest,importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from adaptive_chart_v3192 import pane_sizes,adaptive_rebalance
from stock_trading_context_v3111 import price_context,H,L,C,V

class AdaptiveTests(unittest.TestCase):
    def test_budget(self):
        for budget in (280,350,500):
            for n in range(6):
                names=['price','volume']+['indicator']*n
                sizes,gaps=pane_sizes(names,budget)
                self.assertEqual(sum(sizes)+sum(gaps),budget)
                self.assertGreater(min(sizes),0)
                self.assertEqual(gaps[0],0)
    def test_support_priority(self):
        # Today's high touched resistance but close slipped just below support.
        rows=[{H:11,L:9,C:10,V:100} for _ in range(30)]
        rows[-2]={H:10.5,L:9.5,C:10,V:100}
        rows[-4]={H:10.5,L:9.5,C:10,V:100}
        rows[-3]={H:10.5,L:9.4,C:10,V:100}
        rows[-1]={H:11,L:8.95,C:8.99,V:100}
        ctx=price_context(rows)
        self.assertEqual(ctx['status'],'near_support')
        self.assertFalse(ctx['near_resistance'])
    @unittest.skipUnless(importlib.util.find_spec('plotly'),'requires Plotly')
    def test_fixed_height_trace_integrity(self):
        from plotly.subplots import make_subplots
        from stock_chart_layout_v312 import rebalance
        import plotly.graph_objects as go
        for mobile in (False,True):
            heights=[];price_domains=[]
            for n in (2,3,4,7):
                fig=make_subplots(rows=n,cols=1,shared_xaxes=True)
                fig.add_candlestick(x=[1,2],open=[10,11],high=[12,13],low=[9,10],close=[11,12],row=1,col=1)
                fig.add_bar(x=[1,2],y=[100,200],name='Khối lượng',row=2,col=1)
                for i in range(3,n+1):fig.add_scatter(x=[1,2],y=[30,40],row=i,col=1)
                fig.update_layout(height=500,margin=dict(t=80,b=50),meta={'vn_code':'PHR','vn_tf':'D'})
                fig.add_annotation(xref='paper',yref='paper',x=0,y=1,text='<b>PHR · Company</b><br>1D · MIN TRADING')
                rebalance(fig,mobile=mobile);old=fig.to_dict()['data'];adaptive_rebalance(fig,mobile=mobile,code='PHR',price=27.35,change='-2.84%',color='#FF0000')
                self.assertEqual(old,fig.to_dict()['data']);self.assertEqual(fig.layout.meta['vn_code'],'PHR')
                self.assertIn('27,35',fig.layout.annotations[0].text)
                self.assertAlmostEqual(fig.layout.yaxis.domain[0],fig.layout.yaxis2.domain[1])
                heights.append(fig.layout.height);price_domains.append(fig.layout.yaxis.domain[1]-fig.layout.yaxis.domain[0])
            self.assertEqual(len(set(heights)),1);self.assertGreater(price_domains[0],price_domains[1]);self.assertGreater(price_domains[1],price_domains[2])
if __name__=='__main__':unittest.main()
