"""Windows/local read-only diagnostics; optional bounded refresh via existing authorized collector.
Never publishes R2, writes Git, changes schedule, or prints credentials.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from stock_flow_v3160 import SOURCES,day,calendar,read_source,histories,file_audit,refresh_priority,summary


def audit(root, code=None):
    import pandas as pd
    root=Path(root);data=root/'data'
    df=pd.read_csv(data/'eod_prices.csv',usecols=['Mã','Ngày'],encoding='utf-8-sig',low_memory=False)
    df['Ngày']=df['Ngày'].map({x:day(x) for x in df['Ngày'].dropna().drop_duplicates()})
    from stock_stats_v3153 import INDEX
    df=df.loc[df['Mã'].str.fullmatch(r'[A-Z0-9]{3}',na=False)&~df['Mã'].isin(INDEX)]
    asof=df['Ngày'].dropna().max()
    if not isinstance(asof,str):raise ValueError('No EOD date')
    codes=sorted(df.loc[df['Ngày']==asof,'Mã'].unique())
    dates=calendar(df,codes,asof,data/'index_prices.csv');result={}
    for s in SOURCES:
        frame,status=read_source(data,s);hist=histories(frame,asof)
        r=file_audit(data,s,frame,status,codes,dates,asof)
        r['refresh_priority']=refresh_priority(codes,hist,dates,asof)
        if code:
            own=hist.get(code,{})
            r['selected']={'code':code,'latest':max(own,default=None),'windows':{n:summary(own,dates,asof,n) for n in (1,5,10,20)}}
        result[s]=r
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',default=str(Path(__file__).resolve().parent));p.add_argument('--code');p.add_argument('--refresh-source',choices=list(SOURCES));p.add_argument('--max-symbols',type=int,default=6);p.add_argument('--allow-authorized-collector',action='store_true');args=p.parse_args()
    root=Path(args.root).resolve();code=args.code.strip().upper() if args.code else None
    try:
        result=audit(root,code)
        print(json.dumps(result,ensure_ascii=True,indent=2))
        if not args.refresh_source:return 0
        if sys.platform!='win32' or not args.allow_authorized_collector:
            print('BLOCK: run only on authorized Windows machine with explicit flag. No changes.');return 2
        if not 1<=args.max_symbols<=18:return 2
        r=result[args.refresh_source]
        if r['status']=='File không hợp lệ':print('BLOCK: invalid existing source; inspect before refresh.');return 2
        chosen=r['refresh_priority'][:args.max_symbols]
        if code:chosen=[code] if code in r['refresh_priority'] else []
        if not chosen:print('No incomplete ticker selected.');return 0
        script='foreign_stock_collector.py' if args.refresh_source=='foreign' else 'proprietary_flow_collector.py'
        print('AUTHORIZED REFRESH:',args.refresh_source,','.join(chosen),flush=True)
        run=subprocess.run([sys.executable,str(root/script),'--collect','--symbols',','.join(chosen),'--max-symbols',str(len(chosen))],cwd=root,timeout=650)
        after=audit(root,code);print(json.dumps(after,ensure_ascii=True,indent=2))
        print('No R2 publication. Check existing authorized publishing workflow and compare hashes.')
        return run.returncode
    except (OSError,ValueError,KeyError,TypeError,subprocess.TimeoutExpired) as e:
        print('AUDIT BLOCK:',type(e).__name__);return 2

if __name__=='__main__':sys.exit(main())
