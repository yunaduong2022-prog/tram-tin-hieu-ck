"""Offline review of a folder of approved profile JSONs, without installing or publishing them."""
import argparse,json
from pathlib import Path
from datetime import date
import company_profile_v3318f3e2f as F
import company_profile_sources_v3318f3e2e as E
import company_profile_v3318f3e2d as M

def review(folder,root,asof):
    cat=E.catalog(root,asof);codes=set((cat or {}).get('stocks',{}));result=[]
    if not codes:raise ValueError('Missing recent catalog; no intake allowed')
    for p in sorted(Path(folder).rglob('*.json')):
        try:
            if p.is_symlink() or p.stat().st_size>1_000_000:raise ValueError('unsafe file')
            x=json.loads(p.read_text(encoding='utf-8-sig'));c=x.get('symbol');sections=[k for k in F.SECTIONS if k in x]
            if x.get('schema')!=1 or c not in codes or x.get('display_rights_confirmed') is not True or not M.text(x.get('reviewed_by')):raise ValueError('schema, scope or approval missing')
            if not sections or not all(F.valid_section(k,x[k],asof) for k in sections):raise ValueError('section validation failed')
            result.append(dict(file=str(p.relative_to(folder)),symbol=c,status='VALID_STRUCTURE_ONLY',sections=sections))
        except (OSError,ValueError,TypeError,AttributeError,UnicodeError) as e:result.append(dict(file=str(p.relative_to(folder)),status='REJECT',reason=str(e)))
    return dict(catalog_date=cat['date'],catalog_count=len(codes),files=result,note='Structural check only; independently verify facts and rights before staging. No files copied or published.')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--data-root',type=Path,default=Path(__file__).resolve().parent/'data');p.add_argument('--as-of',type=date.fromisoformat,default=E.today());a=p.parse_args()
    if not a.input.is_dir():p.error('Input folder missing')
    r=review(a.input,a.data_root,a.as_of);print(json.dumps(r,ensure_ascii=False,indent=2));raise SystemExit(0 if r['files'] and all(x['status']=='VALID_STRUCTURE_ONLY' for x in r['files']) else 1)
