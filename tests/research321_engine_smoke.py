import ast,sys
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import engine as E, wyckoff as WY, stock_compact_v3021 as C
src=(ROOT/'app.py').read_text();tree=ast.parse(src)
names={'card','row','tag','fp','dir_kind','forecast_card','backtest_card','wyckoff_card','zones_card'}
mod=ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[])
gl={'E':E,'pd':pd,'WYK':WY};exec(compile(mod,'card-functions','exec'),gl)
raw=pd.concat([chunk[chunk['Mã'].isin(['VRE','SSI','FPT'])] for chunk in pd.read_csv(ROOT/'data/eod_prices.csv',chunksize=100000)],ignore_index=True)
for code in ('VRE','SSI','FPT'):
    b=E.clean_raw(raw[raw['Mã']==code]);assert len(b)>35,code
    A={tf:E.analyze_frame(E.add_indicators(E.resample_ohlcv(b,tf)),tf) for tf in ('D','W','M')}
    for tf,a in A.items():
        close=a['g']['Giá đóng cửa'].iat[-1];rsi=a['g']['RSI'].iat[-1]
        C.mtf_summary(E.mtf_conclusion(A),A);C.forecast_zones(a,close,E.TF_NAME[tf]);C.overview(a,E.backtest_stats(a['trades'],a['n'],False),WY.label,'—',rsi,E.TF_NAME[tf])
        for short in (False,True):
            stats=E.backtest_stats(a['trades'],a['n'],short)
            old=gl['backtest_card'](a,tf,code,short);new=gl['backtest_card'](a,tf,code,short,compact=True,stats=stats)
            if stats:
                assert str(stats['n']) in old and str(stats['n']) in new
                assert C.pf_text(stats['pf']) in new
                assert 'T+2' in new and 'Phương pháp' in new
            else: assert old==new
        if a['enough']:
            assert 'Dự báo' in gl['forecast_card'](a,tf,compact=True)
            assert 'wyckoff-detail' in gl['wyckoff_card'](a,compact=True)
        print(code,tf,a['n'],'OK')
print('PASS actual EOD: 3 symbols x 3 timeframes; both backtest directions')
