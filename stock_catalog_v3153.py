"""Research metadata enrichment only; never used for official limits or breadth."""
import csv
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from collections import defaultdict
from stock_metadata_v3151 import UNKNOWN, metadata_rows

SOURCE='VNSTOCK_REFERENCE_SSI'
MAX_CATALOG_DAYS=30
MAX_HISTORY_DAYS=60

def parse_catalog(records):
    from price_colors import exchange
    from security_master import code_of,kind_of
    found={};bad=set()
    for r in records:
        c=code_of(r.get('symbol','')); ex=exchange(r.get('exchange')); kind=kind_of(r.get('type'))
        if not c or not ex or kind!='stock':continue
        s=str(r.get('icb_name','')).strip()
        if s.lower() in ('nan','none','<na>','nat'):s=''
        item={'symbol':c,'exchange':ex,'industry':s[:160]}
        if c in found and found[c]!=item:bad.add(c)
        found[c]=item
    return {c:r for c,r in found.items() if c not in bad}

def read_catalog(root,asof):
    target=date.fromisoformat(asof)
    for p in sorted((Path(root)/'stock_catalog_v3153').glob('*.json'),reverse=True):
        try:
            day=date.fromisoformat(p.stem)
            if not 0<=(target-day).days<=MAX_CATALOG_DAYS:continue
            x=json.loads(p.read_text(encoding='utf-8'))
            if x['schema']!=1 or x['observed_date']!=p.stem or x['source']!=SOURCE:continue
            raw=x['rows']; parsed=parse_catalog([dict(r,type='stock',icb_name=r.get('industry')) for r in raw])
            if len(parsed)!=len(raw):continue
            return p.stem,parsed
        except (OSError,ValueError,TypeError,KeyError):continue
    return None,{}

def historical_hints(root,asof):
    from price_colors import valid_row,VERIFIED_LIMIT_SOURCES
    from security_master import code_of
    target=date.fromisoformat(asof); by_code=defaultdict(lambda:defaultdict(set))
    try:
        with (Path(root)/'price_limits_daily.csv').open(encoding='utf-8-sig',newline='') as f:
            for r in csv.DictReader(f):
                v=valid_row(r)
                if not v or r.get('source') not in VERIFIED_LIMIT_SOURCES:continue
                d,c,ex,*_=v
                if code_of(c) and 0<=(target-date.fromisoformat(d)).days<=MAX_HISTORY_DAYS:by_code[c][d].add(ex)
    except (OSError,ValueError,TypeError):pass
    return {c:(max(days),next(iter(days[max(days)])) if len(days[max(days)])==1 else None) for c,days in by_code.items()}

def ranking_groups(root):
    # Existing MIN sector ranking dataset, not an inferred industry from a company name.
    from stock_metadata_v3151 import NON_SECTORS
    out=defaultdict(list)
    try:
        with (Path(root)/'xep_hang_nganh.csv').open(encoding='utf-8-sig',newline='') as f:
            for r in csv.DictReader(f):
                code=str(r.get('Mã','')).strip().upper();group=str(r.get('Ngành','')).strip()
                if group and group not in NON_SECTORS and not group.startswith('Họ ') and group not in out[code]:out[code].append(group)
    except (OSError,ValueError,TypeError):pass
    return out


def enriched_rows(codes,asof,data_dir=None):
    from price_colors import day_key
    from security_master import evidence
    root=Path(data_dir) if data_dir is not None else Path(__file__).resolve().parent/'data'
    rows=metadata_rows(codes,asof,root); day=day_key(asof)
    if not day:return rows
    catalog_day,catalog=read_catalog(root,day); hints=historical_hints(root,day); known=evidence(root,day); extra_groups=ranking_groups(root)
    # Detect current evidence conflicts instead of resurrecting old exchange from a hint.
    from security_listing import observations
    from security_master import load_exact
    obs=defaultdict(lambda:defaultdict(set))
    for c,r in observations(root,day):obs[c][r['evidence_date']].add(r['exchange'])
    for p in (root/'security_master_daily').glob('*.json'):
        try:
            if not 0<=(date.fromisoformat(day)-date.fromisoformat(p.stem)).days<=14:continue
            for c,r in load_exact(root,p.stem).items():obs[c][p.stem].add(r['exchange'])
        except ValueError:continue
    for c,(d,ex) in hints.items():
        if ex:obs[c][d].add(ex)
        else:obs[c][d].update(('HOSE','HNX'))
    for r in rows:
        c=r['Mã']; cat=catalog.get(c); current=r['Ngày nguồn sàn'] or ''
        conflict=bool(obs[c] and len(obs[c][max(obs[c])])>1 and max(obs[c])>=current)
        if c in extra_groups:
            groups=tuple(dict.fromkeys([g for g in r['Nhóm ngành'] if g!=UNKNOWN]+extra_groups[c]))
            r.update({'Ngành':' / '.join(groups),'Nhóm ngành':groups})
        if cat and r['Ngành']==UNKNOWN and cat['industry']:
            label='ICB: '+cat['industry'];r.update({'Ngành':label,'Nhóm ngành':(label,)})
        if conflict or known.get(c,{}).get('security_type')=='other':
            r.update({'Sàn':UNKNOWN,'Ngày nguồn sàn':None,'Nguồn sàn':'Xung đột hoặc không phải cổ phiếu'})
            continue
        if cat and catalog_day>=current:
            if catalog_day==current and r['Sàn'] not in (UNKNOWN,cat['exchange']):
                r.update({'Sàn':UNKNOWN,'Ngày nguồn sàn':None,'Nguồn sàn':'Xung đột nguồn cùng ngày'})
            else:r.update({'Sàn':cat['exchange'],'Ngày nguồn sàn':catalog_day,'Nguồn sàn':SOURCE})
        elif r['Sàn']==UNKNOWN and c in hints:
            d,ex=hints[c]
            if ex and (date.fromisoformat(day)-date.fromisoformat(d)).days>14 and not any(t>d for t in obs[c]):
                r.update({'Sàn':ex,'Ngày nguồn sàn':d,'Nguồn sàn':'SSI_PRICE_LIMITS_HISTORICAL (tham khảo cũ)'})
    return rows

def collect(root):
    # Run only on a registered Windows device with permission; no cloud provider calls.
    from vnstock import Reference
    records=Reference('ssi').equity.list().to_dict('records')
    rows=parse_catalog(records)
    if len(rows)<300 or len({r['exchange'] for r in rows.values()})!=3:raise ValueError('Danh mục thiếu hoặc sai schema; không lưu')
    day=datetime.now(timezone(timedelta(hours=7))).date().isoformat()
    folder=Path(root)/'stock_catalog_v3153';folder.mkdir(parents=True,exist_ok=True)
    p=folder/f'{day}.json'
    if p.exists():
        _,old=read_catalog(root,day)
        if any(c not in rows or rows[c]!=r for c,r in old.items()):raise ValueError('Danh mục mới thiếu hoặc xung đột; giữ snapshot cũ')
    tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps({'schema':1,'source':SOURCE,'observed_date':day,'rows':[rows[c] for c in sorted(rows)]},ensure_ascii=False,indent=2)+'\n',encoding='utf-8');tmp.replace(p)
    print('Catalog snapshot',day,len(rows),'stocks; ICB',sum(bool(r['industry']) for r in rows.values()))

if __name__=='__main__':collect(Path('data'))
