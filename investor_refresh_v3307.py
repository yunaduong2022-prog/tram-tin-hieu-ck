"""Refresh only verified source archives; missing sessions stay missing."""
import argparse
from pathlib import Path
import csv
from datetime import datetime
import json
import subprocess
import sys
from urllib.request import Request,urlopen
from urllib.parse import urlsplit
import pandas as pd
from cafef_market_daily import INDEX_CODES
from investor_compact_v3307 import VN, BLS_ICS, parse_bls_ics, valid_flow


def sessions(root):
    result=[]
    for file in ('index_prices.csv','eod_prices.csv'):
        p=root/'data'/file
        if not p.is_file():continue
        days=set()
        with p.open(encoding='utf-8-sig',newline='') as f:
            for r in csv.DictReader(f):
                try:
                    if r['Mã'].strip().upper() not in INDEX_CODES or not 0<float(r['Giá đóng cửa'])<float('inf'):continue
                    for fmt in ('%d/%m/%Y','%Y-%m-%d'):
                        try:day=datetime.strptime(r['Ngày'],fmt).date();break
                        except ValueError:continue
                    else:continue
                    if day<=datetime.now(VN).date():days.add(day)
                except (ValueError,KeyError,TypeError):continue
        result.append(days)
    if not result or not any(result):raise ValueError('No observed VNINDEX sessions')
    # Same existing index identifiers, no generated weekdays.
    return sorted(set.union(*result))[-20:]


def refresh_flows(root):
    for day in reversed(sessions(root)):
        for kind,script,folder in [('foreign','cafef_market_daily.py','cafef_market_daily'),('proprietary','hose_report_daily.py','hose_proprietary_daily')]:
            if valid_flow(root,day,kind) is not None:continue
            p=root/'data'/folder/(day.isoformat()+'.json');before=p.read_bytes() if p.is_file() else None
            try:
                result=subprocess.run([sys.executable,str(root/script),'--repo',str(root),'--date',day.isoformat()],cwd=root,timeout=110,check=False)
                if result.returncode!=0 or valid_flow(root,day,kind) is None:raise ValueError('Not verified')
                print('VERIFIED',day,kind,flush=True)
            except (ValueError,subprocess.TimeoutExpired,OSError) as exc:
                if before is not None:p.write_bytes(before)
                elif p.is_file():p.unlink()
                print('MISSING',day,kind,type(exc).__name__,flush=True)
    for kind in ('foreign','proprietary'):
        ds=sessions(root);print('COVERAGE',kind,sum(valid_flow(root,d,kind) is not None for d in ds),'/',len(ds))


def refresh_calendar(root):
    req=Request(BLS_ICS,headers={'User-Agent':'MIN-Research/3.3.0.7','Accept':'text/calendar,*/*'})
    with urlopen(req,timeout=15) as response:
        u=urlsplit(response.geturl())
        if u.scheme!='https' or u.hostname not in ('www.bls.gov','bls.gov'):raise ValueError('unexpected calendar host')
        raw=response.read(2_000_001)
    if len(raw)>2_000_000:raise ValueError('calendar too large')
    text=raw.decode('utf-8-sig');now=datetime.now(VN)
    if not any(e[0]>=now for e in parse_bls_ics(text)):raise ValueError('no recognized upcoming releases')
    p=root/'data'/'investor_bls_calendar.json';p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps({'fetched':now.isoformat(),'ics':text},ensure_ascii=False)+'\n',encoding='utf8');tmp.replace(p)
    print('Verified BLS calendar saved')

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--repo',default='.');ap.add_argument('--calendar-only',action='store_true');args=ap.parse_args();root=Path(args.repo).resolve()
    if not args.calendar_only:refresh_flows(root)
    try:refresh_calendar(root)
    except (OSError,ValueError,UnicodeError) as exc:print('BLS not verified; previous archive retained:',type(exc).__name__)
