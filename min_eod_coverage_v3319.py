"""Read-only coverage gate; no inferred prices, listing status or index membership."""
import argparse, datetime as dt, json
from pathlib import Path
from collections import Counter
from cafef_market_daily import latest_session, VN
from security_master import audit, evidence, code_of
from sync_price_limits import eod_day, latest_prices, load_saved
from ssi_market_breadth import load_breadth, index_close
from hose_breadth_daily import load as load_hose
from listing_transfer_20261228 import CODES, CUTOVER


def summarize(day, rows, known, prices, limits, breadth, now):
    fresh={s for s in prices if code_of(s)}
    by_symbol={r['symbol']:r for r in rows}
    unknown=sorted(s for s in fresh if known.get(s,{}).get('exchange') not in ('HOSE','HNX','UPCOM'))
    missing_limits=sorted(s for s in fresh if (day,s) not in limits or limits[day,s][2]!=known.get(s,{}).get('exchange') or not limits[day,s][5]<=prices[s]<=limits[day,s][4])
    transfer=day>=CUTOVER
    wrong=sorted(s for s in CODES if known.get(s,{}).get('exchange')!='HOSE') if transfer else []
    missing=sorted(CODES-fresh) if transfer else []
    reasons=[]
    if not fresh: reasons.append('NO_CURRENT_STOCK_EOD')
    if now.weekday()<5 and now.hour>=17 and day<now.date().isoformat(): reasons.append('LATEST_WEEKDAY_EOD_NOT_CONFIRMED_CHECK_HOLIDAY')
    if dt.date.fromisoformat(day)>now.date() or (day==now.date().isoformat() and now.hour<17): reasons.append('SESSION_NOT_FINAL')
    if unknown: reasons.append('EOD_EXCHANGE_UNKNOWN')
    if missing_limits: reasons.append('EXACT_LIMITS_MISSING_OR_CONFLICT')
    if not breadth: reasons.append('EXACT_BREADTH_MISSING')
    expected_hose={s for s,r in known.items() if r.get('exchange')=='HOSE' and r.get('security_type')=='stock'}
    hose_missing=sorted(expected_hose-fresh)
    if transfer and hose_missing: reasons.append('KNOWN_HOSE_EOD_UNRESOLVED_NOT_PROOF_OF_NO_TRADE')
    if wrong: reasons.append('TRANSFER_CLASSIFICATION_UNRESOLVED')
    if missing: reasons.append('TRANSFER_EOD_UNRESOLVED_NOT_PROOF_OF_NO_TRADE')
    return dict(date=day,status='INCOMPLETE' if reasons else 'CHECKED_SCOPE_ONLY',reasons=reasons,stock_eod_count=len(fresh),known_hose_count=len(expected_hose),known_hose_eod_present=len(expected_hose&fresh),known_hose_eod_unresolved=hose_missing,audit_count=len(rows),audit_states=dict(Counter(r['data_status'] for r in rows)),exchange_unknown=unknown,limits_unresolved=missing_limits,transfer_roster_count=len(CODES) if transfer else 0,transfer_exchange_unresolved=wrong,transfer_eod_unresolved=missing,transfer_eod_present=len(CODES&fresh) if transfer else 0,transfer_stale=[s for s in missing if by_symbol.get(s,{}).get('data_status')=='STALE_EOD'],note='Git data only; absence does not prove no trading. Not a certification of total market, R2, or production.')


def inspect(root,now):
    root=Path(root);day=eod_day(root);data=root/'data'
    if latest_session(root)!=day: raise ValueError('INDEX_EOD_DATE_MISMATCH')
    prices=latest_prices(root,day)
    breadth=load_breadth(data,day) or load_hose(data,day,index_close(root,day))
    return summarize(day,audit(root,day),evidence(data,day),prices,load_saved(root),breadth,now)


def main():
    p=argparse.ArgumentParser();p.add_argument('--repo',default='.');p.add_argument('--out',required=True);a=p.parse_args()
    try: result=inspect(a.repo,dt.datetime.now(VN))
    except Exception as exc: result=dict(status='INCOMPLETE',reasons=['AUDIT_FAILED',type(exc).__name__])
    out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('V3319 COVERAGE:',result['status'],result['reasons']);raise SystemExit(0 if result['status']=='CHECKED_SCOPE_ONLY' else 2)
if __name__=='__main__':main()
