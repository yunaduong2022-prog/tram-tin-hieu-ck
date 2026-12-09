"""Catalog existing source-qualified research, no invented quarters or cross-source fusion."""
from pathlib import Path
import research_data_v301 as R
from stock_workspace_v302 import quarterly


def profile_record(code,root=R.ROOT,asof=None):
    code=R.symbol(code)
    blocks=R.financial_blocks(code,root)
    growth=R.quarterly_growth(code,root)
    try: quarters=quarterly(code,root,asof); error=''
    except (ValueError,TypeError,KeyError,OSError): quarters=[]; error='File quý không hợp lệ'
    p=R.profile(code,root)
    return {'code':code,'profile':p,'financial_blocks':blocks,'quarter_growth_yoy_pct':growth,
            'reviewed_discrete_quarters_vnd':quarters,'quarter_error':error}


def coverage(codes,root=R.ROOT,asof=None):
    out=[]
    for code in sorted(set(map(str,codes))):
        if code.upper() in ('VNINDEX','VN-INDEX','VNI','VN INDEX','^VNINDEX'):continue
        try: r=profile_record(code,root,asof)
        except ValueError: continue
        p=r['profile']; blocks=r['financial_blocks']; q=r['reviewed_discrete_quarters_vnd']
        out.append({'Mã':code,'Tên':p['name'] if p['name']!=code else '', 'Số nguồn FA':len(blocks),
                    'Nguồn FA':'; '.join(x['file'] for x in blocks),'Quý YoY có số':sum(x['growth'] is not None for x in r['quarter_growth_yoy_pct']),
                    'Quý tuyệt đối':len(q),'Quý đủ DT và LNST mẹ':sum(x['revenue_vnd'] is not None and x['parent_profit_vnd'] is not None for x in q),
                    'Lỗi file quý':r['quarter_error']})
    return out


def export_catalog(codes, output, root=R.ROOT, asof=None):
    """Explicit local export; one symbol per JSON, no generated data in the repository."""
    import json
    import os
    import tempfile
    output=Path(output); output.mkdir(parents=True,exist_ok=True)
    count=0
    for code in sorted(set(map(str,codes))):
        if code.upper() in ('VNINDEX','VN-INDEX','VNI','VN INDEX','^VNINDEX'):continue
        try: record=profile_record(code,root,asof)
        except ValueError:continue
        # Write only derived records, never overwrite source BCTC or existing research files.
        fd,tmp=tempfile.mkstemp(dir=output,suffix='.tmp')
        try:
            with os.fdopen(fd,'w',encoding='utf-8') as f:json.dump(record,f,ensure_ascii=False,allow_nan=False,indent=2)
            os.replace(tmp,output/f'{record["code"]}.json')
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
        count+=1
    return count


if __name__=='__main__':
    import argparse,csv
    from datetime import date
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',required=True,help='New empty folder OUTSIDE repo')
    parser.add_argument('--asof',default=date.today().isoformat())
    args=parser.parse_args(); output=Path(args.out).resolve(); repo=R.ROOT.resolve().parent
    if output==repo or repo in output.parents or (output.exists() and any(output.iterdir())):
        parser.error('Choose a new empty directory outside the repository')
    codes={r['Mã'] for r in R.rows(R.ROOT,'eod_prices.csv')}
    print('Exported',export_catalog(codes,output,asof=date.fromisoformat(args.asof)),'symbol records')
