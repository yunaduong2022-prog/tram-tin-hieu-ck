import unittest,tempfile,json
from pathlib import Path
import pandas as pd
import phr_money_flow_v3318f2 as F
from proprietary_flow_collector import COLUMNS

D=['2025-09-30','2025-10-01','2025-10-02','2025-10-03','2025-10-06','2025-10-07','2025-10-08']
ASOF=D[-2]

def fixture(root, missing=(), gross=True):
    daily=pd.DataFrame([{'Mã':s,'Ngày':d,'Giá đóng cửa':20,'Khối lượng khớp lệnh':1e6} for d in D for s in ('PHR','VNINDEX')])
    for kind,source in [('foreign','SSI_IBOARD_PUBLIC_FOREIGN'),('proprietary','HOSE_PROPRIETARY_REPORT_VND')]:
        rows=[]
        for i,d in enumerate(D):
            if (kind,d) in missing:continue
            n=(0 if i==2 else 1e9) if kind=='foreign' else -2e9
            rows.append(dict(trading_date=d,symbol='PHR',buy_val=max(n,0) if gross else None,sell_val=max(-n,0) if gross else None,net_val=n,data_source=source,collected_utc='2025-10-09T00:00:00Z'))
        pd.DataFrame(rows,columns=COLUMNS).to_csv(Path(root)/F.FILES[kind],index=False)
    return daily

class TestFlow(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.daily=fixture(self.root)
    def m(self,mode):return F.model(self.daily,'PHR',ASOF,mode,self.root)
    def test_periods(self):
        self.assertEqual(self.m('Phiên')['dates'],[ASOF]);self.assertEqual(self.m('Tuần')['dates'],D[4:6]);self.assertEqual(self.m('Tháng')['dates'],D[1:6]);self.assertEqual(self.m('Quý')['dates'],D[1:6]);self.assertEqual(self.m('Tuần')['totals'],{'foreign':2e9,'proprietary':-4e9})
    def test_future_and_zero(self):
        m=self.m('Quý');self.assertNotIn(D[-1],m['chart_dates']);self.assertNotIn(D[-1],m['hist']['foreign']);self.assertEqual(m['hist']['foreign'][D[2]]['net_val'],0)
    def test_gap(self):
        fixture(self.root,missing=[('proprietary',D[2])]);m=self.m('Tháng');self.assertIsNone(m['totals']['proprietary']);self.assertEqual(m['audit']['proprietary']['covered'],4);self.assertEqual(F.cumulative([1,None,2]),[1,None,None]);self.assertEqual(F.cumulative([0,2]),[0,2])
    def test_net_only(self):
        fixture(self.root,gross=False);m=self.m('Tuần');fig=F.figure(m,'foreign',True);self.assertEqual(list(fig.data[0].y),[None,None]);self.assertEqual(list(fig.data[2].y),[1,1]);self.assertEqual(m['totals']['foreign'],2e9)
    def test_unknown_calendar(self):
        self.assertEqual(F.select_period(D[1:6],ASOF,'Quý'),(D[1:6],False));self.assertEqual(F.select_period(D[:5],ASOF,'Phiên'),([],False));self.daily=self.daily[self.daily['Ngày']>=D[1]];self.assertIsNone(self.m('Quý')['totals']['foreign'])
    def test_duplicate_file(self):
        p=self.root/F.FILES['proprietary'];d=pd.read_csv(p);pd.concat([d,d]).to_csv(p,index=False);m=self.m('Tuần');self.assertEqual(m['audit']['proprietary']['status'],'File R2 không hợp lệ');self.assertIsNone(m['totals']['proprietary'])
    def test_bad_source_and_reconciliation(self):
        p=self.root/F.FILES['foreign'];d=pd.read_csv(p);d.loc[d.trading_date.eq(ASOF),'data_source']='UNKNOWN';d.loc[d.trading_date.eq(D[4]),'net_val']=100e9;d.to_csv(p,index=False);m=self.m('Tuần');self.assertEqual(m['audit']['foreign']['rejected'],2);self.assertIsNone(m['totals']['foreign'])
    def report(self,dt,rows,valid=True):
        folder=self.root/'hose_proprietary_daily';folder.mkdir(exist_ok=True);(folder/(dt+'.json')).write_text(json.dumps(dict(schema=1,date=dt,market='HOSE',detail_valid=True,detail_reconciled=valid,detail_count=len(rows),detail_rows=rows)))
    def test_hose_fallback(self):
        fixture(self.root,missing=[('proprietary',D[4]),('proprietary',ASOF)]);r=dict(symbol='PHR',buy=1e9,sell=0,net=1e9);self.report(D[4],[r]);self.report(ASOF,[dict(r,symbol='IDC')]);m=self.m('Tuần');self.assertEqual(m['audit']['proprietary']['fallback'],1);self.assertIsNone(m['totals']['proprietary']);self.assertNotIn(ASOF,m['hist']['proprietary'])
        self.report(ASOF,[r],False);self.assertIsNone(self.m('Tuần')['totals']['proprietary']);self.report(ASOF,[r]);self.assertEqual(self.m('Tuần')['totals']['proprietary'],2e9)
    def test_hose_does_not_override(self):
        self.report(ASOF,[dict(symbol='PHR',buy=99e9,sell=0,net=99e9)]);self.assertEqual(self.m('Phiên')['totals']['proprietary'],-2e9)
    def test_turnover_and_table(self):
        m=self.m('Tuần');self.assertEqual(m['avg'],20);self.assertIsNone(m['ratio']);t=F.table(m);self.assertEqual(t.iloc[0]['Ngày'],ASOF);self.assertEqual(t.iloc[0]['Tự doanh Ròng (tỷ)'],-2);self.assertEqual(t.iloc[0]['Nguồn Tự doanh'],'HOSE_PROPRIETARY_REPORT_VND')
    def test_figures_themes_and_controls(self):
        for mode in F.MODES:
            m=self.m(mode)
            for dark in (True,False):
                self.assertIn('min-f2-kpis',F.kpi_html(m,dark));self.assertEqual(len(F.figure(m,'cumulative',dark).data),2)
                for k in F.FILES:self.assertEqual(len(F.figure(m,k,dark).data),3)
    def test_symbol_scope(self):self.assertFalse(F.render(None,'IDC',None,None))

if __name__=='__main__':unittest.main()
