"""Compare old/new DWM and screener against actual local EOD CSV, without UI/network.
Run from staging folder: python verify_data.py <repository> [number of stocks]
"""
import ast, sys, time, warnings
from pathlib import Path
warnings.filterwarnings('ignore',category=FutureWarning)
ROOT=Path(__file__).resolve().parent
repo=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(repo));sys.path.insert(0,str(ROOT/'after'))
import pandas as pd
import engine as E
from pandas.testing import assert_frame_equal, assert_series_equal

def extract(path):
    tree=ast.parse(path.read_text(encoding='utf-8-sig'))
    names={'_slim_f32','build_frames'}; const={'DAILY_KEEP','W_KEEP','KEEP_F64'}
    nodes=[]
    for n in tree.body:
        if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id in const for t in n.targets):nodes.append(n)
        if isinstance(n,ast.FunctionDef) and n.name in names:
            n.decorator_list=[];nodes.append(n)
    ns={'pd':pd,'E':E};exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),ns);return ns

def main():
    n=int(sys.argv[2]) if len(sys.argv)>2 else 24
    base=extract(ROOT/'before'/'app.py');new=extract(ROOT/'after'/'app.py')
    raw=E.clean_raw(pd.read_csv(repo/'data'/'eod_prices.csv',dtype={'Mã':str}))
    assert_frame_equal(raw,E.clean_raw(raw),check_exact=True)
    sizes=raw.groupby('Mã').size()
    codes=sizes.sort_values().index.tolist()
    selected={codes[i*(len(codes)-1)//max(n-1,1)] for i in range(n)}
    raw=raw[raw['Mã'].isin(selected)].copy()
    cols=['Mã','Ngày']+E.NUMERIC_COLS
    assert_series_equal(raw.sort_values('Ngày').groupby('Mã')['Giá đóng cửa'].last(),raw[['Ngày','Mã','Giá đóng cửa']].sort_values('Ngày').groupby('Mã')['Giá đóng cửa'].last(),check_exact=True)
    t=time.monotonic();a=base['build_frames'](raw,E.ENGINE_VERSION);old_sec=time.monotonic()-t
    t=time.monotonic();b=new['build_frames'](raw,E.ENGINE_VERSION);new_sec=time.monotonic()-t
    for tf in ('D','W','M'):assert_frame_equal(a[tf],b[tf],check_exact=True,check_dtype=True)
    assert_frame_equal(a['D'].sort_values(['Mã','Ngày']).drop_duplicates('Mã',keep='last')[cols],b['D'][cols].sort_values(['Mã','Ngày']).drop_duplicates('Mã',keep='last'),check_exact=True)
    market,_=E.market_series(raw)
    assert_frame_equal(E.build_screener(a,market),E.build_screener(b,market),check_exact=True)
    print(f'PASS: {len(selected)} symbols, {len(raw)} raw rows; D/W/M sizes {[len(b[t]) for t in ("D","W","M")]}; exact values and dtypes; screener exact; old {old_sec:.2f}s, new {new_sec:.2f}s')

if __name__=='__main__':main()
