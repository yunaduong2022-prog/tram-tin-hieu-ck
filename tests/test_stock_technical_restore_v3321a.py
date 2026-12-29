import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pandas as pd
from stock_technical_restore_v3321a import historical_day,render_trading
from stock_trading_context_v3111 import price_context,H,L,C,V

class Stub:
    def __init__(self):self.out=[]
    def __getattr__(self,k):return lambda text:self.out.append(str(text))

def sample():
    return pd.DataFrame({'Mã':['PHR','PHR'],'Ngày':pd.to_datetime(['2026-12-25','2026-12-28']),'Giá đóng cửa':[25.8,24.75]})

def test_historical_valid():assert historical_day(sample(),'PHR',24.75,'2026-12-28')=='28/12/2026'
def test_reject_price_mismatch():assert historical_day(sample(),'PHR',25,'2026-12-28') is None
def test_reject_other_symbol():assert historical_day(sample(),'HPG',24.75,'2026-12-28') is None
def test_reject_future():assert historical_day(sample(),'PHR',24.75,'2026-12-25') is None
def test_reject_duplicates():assert historical_day(pd.concat([sample(),sample().tail(1)]),'PHR',24.75,'2026-12-28') is None
def test_missing():assert historical_day(pd.DataFrame(),'PHR',24.75,'2026-12-28') is None

def test_resistance_warning():
    f={k:dict(enough=True,dir=1) for k in 'DWM'}
    ctx=price_context([{H:11,L:9,C:10,V:100}]*30+[{H:11.2,L:10,C:10.8,V:200}])
    s=Stub();render_trading(s,f,{},dict(state='BASE_HL',entry=10,stop=9,close=10.8),ctx,fresh=False,historical='28/12/2026')
    text=' '.join(s.out);assert 'CÓ THỂ TRADING' in text and 'Không mua đuổi' in text and 'Không phải tín hiệu hiện tại' in text
    assert 'Điểm tham chiếu:' not in text

def test_no_fresh_data():
    s=Stub();render_trading(s,{}, {},None,None,fresh=False);assert 'Chưa đủ dữ liệu' in ' '.join(s.out)
