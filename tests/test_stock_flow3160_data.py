import unittest,tempfile,json,hashlib
from pathlib import Path
import pandas as pd
from stock_flow_v3160 import read_source,calendar,price_maps,histories,file_audit,summary
from proprietary_flow_collector import COLUMNS

D=pd.bdate_range('2025-01-02',periods=25)
def fixture(source='VNSTOCK5_VCI_FOREIGN'):
    return pd.DataFrame([dict(trading_date=d.strftime('%Y-%m-%d'),symbol='AAA',buy_vol=100,buy_val=2e9,sell_vol=50,sell_val=1e9,net_vol=50,net_val=1e9,data_source=source,collected_utc='2025-02-08T00:00:00Z') for d in D],columns=COLUMNS)

class DataTests(unittest.TestCase):
    def test_read_missing_invalid_source_and_dupe(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'foreign_stock_flow.csv'
            self.assertEqual(read_source(t,'foreign')[1],'Thiếu file')
            fixture('CAFEF_TEST').to_csv(p,index=False);self.assertEqual(read_source(t,'foreign')[1],'File không hợp lệ')
            d=fixture();pd.concat([d,d]).to_csv(p,index=False);self.assertEqual(read_source(t,'foreign')[1],'File không hợp lệ')
            d.to_csv(p,index=False);self.assertEqual(read_source(t,'foreign')[1],'Hợp lệ')
    def test_calendar_prices_audit(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);p=root/'foreign_stock_flow.csv';d=fixture();d.to_csv(p,index=False)
            eod=pd.DataFrame({'Mã':['AAA']*len(D),'Ngày':D,'Giá đóng cửa':[20]*len(D),'Khối lượng khớp lệnh':[1e6]*len(D)})
            end=D[-1].strftime('%Y-%m-%d');dates=calendar(eod,['AAA','BBB'],end,None)
            self.assertEqual(len(dates),25);turn,px=price_maps(eod,['AAA'],dates);self.assertEqual(turn['AAA'][end],20);self.assertEqual(px['AAA'][end],20)
            data,status=read_source(root,'foreign');h=histories(data,end);self.assertEqual(summary(h['AAA'],dates,end,20,turn['AAA'])['ratio'],5)
            folder=root/'.cloud_sync';folder.mkdir();(folder/'synced.json').write_text(json.dumps({'files':{'data/'+p.name:hashlib.sha256(p.read_bytes()).hexdigest()},'created_utc':'2025-02-08'}))
            r=file_audit(root,'foreign',data,status,['AAA','BBB'],dates,end);self.assertEqual((r['with_history'],r['same_day'],r['complete20'],r['manifest_status']),(1,1,1,'Khớp'))
            p.write_bytes(p.read_bytes()+b'\n');self.assertEqual(file_audit(root,'foreign',data,status,['AAA','BBB'],dates,end)['manifest_status'],'Không khớp')
    def test_future_cut_and_duplicate_price(self):
        d=fixture();end=D[-2].strftime('%Y-%m-%d');self.assertNotIn(D[-1].strftime('%Y-%m-%d'),histories(d,end)['AAA'])
        eod=pd.DataFrame({'Mã':['AAA','AAA'],'Ngày':[D[0],D[0]],'Giá đóng cửa':[20,21],'Khối lượng khớp lệnh':[1e6,1e6]});self.assertEqual(price_maps(eod,['AAA'],[D[0].strftime('%Y-%m-%d')]),({},{ }))
