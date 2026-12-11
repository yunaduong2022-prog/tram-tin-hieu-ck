"""Local, read-only diagnostic. No credentials, publication or provider calls."""
import argparse
from pathlib import Path
import pandas as pd
from foreign_session_card import build_summary,calendar_sessions,latest_available

def audit(root,code,asof):
    root=Path(root);p=root/'data/foreign_stock_flow.csv';cal=root/'data/index_prices.csv'
    if not p.is_file():return {'status':'MISSING_FOREIGN_FILE'}
    from proprietary_flow_collector import validate
    frame=validate(pd.read_csv(p,encoding='utf-8-sig',dtype={'symbol':str,'trading_date':str},low_memory=False))
    if not frame.data_source.astype(str).str.startswith(('VNSTOCK5_VCI_FOREIGN','SSI_IBOARD_PUBLIC_FOREIGN')).all():raise ValueError('Wrong foreign source')
    sessions=calendar_sessions(None,asof,cal,period=20)
    m=build_summary(frame,code,asof,sessions,period=20)
    old=latest_available(frame,code,asof,None,calendar_path=cal)
    return {'status':'CURRENT' if m['today'] is not None else 'STALE_OR_MISSING','requested':str(asof),'latest_symbol':str(m['latest']),'coverage20':m['coverage'],'calendar20':len(sessions),'prior_coverage20':old[1]['coverage'] if old else None,'sources':sorted(set(frame.loc[frame.symbol.eq(code),'data_source'].astype(str))), 'file_latest':str(frame.trading_date.max())}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',default='.');p.add_argument('--code',required=True);p.add_argument('--asof',required=True);a=p.parse_args();print(audit(a.root,a.code.upper(),a.asof))
