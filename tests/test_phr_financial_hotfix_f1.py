import unittest
from decimal import Decimal
from contextlib import nullcontext
from unittest.mock import patch
import financial_easy_read_v3318 as F
from test_financial_easy_read_v3318 import P,Q,t

class Native(unittest.TestCase):
    def test_new_aliases_and_units(self):
        d,_,_=F.table_series({'cash':t([('Tổng cộng tài sản','1.000','1.200'),('Tài sản ngắn hạn','300','400'),('Nợ ngắn hạn','10','20'),('Chi phí tài chính','30','40')],('Chỉ tiêu','Quý 3/2025 (tỷ đồng)','Quý 3/2026 (tỷ đồng)'))})
        for k,v in {'assets':1200,'current_assets':400,'current_liabilities':20,'financial_expense':40}.items():self.assertEqual(d[k][(2026,3)],v)
    def test_isolated_units(self):
        d,_,_=F.table_series({'cash':t([('Tổng tài sản','100','200')],('Chỉ tiêu','Q3/25 (tỷ đồng)','Q3/26'))});self.assertEqual(d['assets'],{(2025,3):100})
        d,_,_=F.table_series({'cash':t([('Q3/25','100','200')],('Quý','CFO (tỷ đồng)','CFI (triệu đồng)'))});self.assertEqual(d['cfo'],{(2025,3):100});self.assertFalse(d['cfi'])
    def test_native_figure(self):
        d,_,_=F.snapshot_series(P,Q);qs=F.quarters_in(d,('revenue','parent_profit'))
        for dark in (True,False):
            fig=F.native_figure(d,('revenue','parent_profit'),qs,dark)
            bars=[tr for tr in fig.data if tr.type=='bar'];self.assertEqual(len(bars),2)
            self.assertIn(None,bars[1].y);self.assertIn(0,bars[1].y);self.assertIn(-5,bars[1].y)
            self.assertEqual(len([tr for tr in fig.data if tr.type=='scatter']),1)
            self.assertIn('Tỷ đồng',fig.layout.yaxis.title.text)
    def test_native_render(self):
        class Fake:
            def __init__(self):self.charts=[];self.notes=[]
            def columns(self,n):return [nullcontext() for _ in range(n)]
            def container(self,**kw):return nullcontext()
            def expander(self,*a,**kw):return nullcontext()
            def plotly_chart(self,fig,**kw):self.charts.append(kw['key'])
            def caption(self,x):self.notes.append(x)
            def markdown(self,*a,**kw):pass
            def metric(self,*a,**kw):pass
            def info(self,x):self.notes.append(x)
            def warning(self,x):self.notes.append(x)
            def dataframe(self,*a,**kw):pass
        d,_,c=F.snapshot_series(P,Q);st=Fake();F.native_render(st,d,c)
        self.assertEqual(len(set(st.charts)),6)
        self.assertFalse(F.render(st,'HPG',None))
        st=Fake();d,_,c=F.snapshot_series({},Q);F.native_render(st,d,c)
        self.assertEqual(st.charts,['phr3318f1_fin_2']);self.assertTrue(any('Chưa có dữ liệu' in x for x in st.notes))
    def test_canonical_failure_does_not_hide_available_tables(self):
        with patch.dict('sys.modules',{'stock_research_premium_v3172':None}), patch.object(F,'native_render') as render:
            self.assertTrue(F.snapshot_render(object(),'PHR',(None,P)))
            self.assertTrue(render.call_args.args[-1]);self.assertIn((2026,3),render.call_args.args[1]['assets'])
if __name__=='__main__':unittest.main()
