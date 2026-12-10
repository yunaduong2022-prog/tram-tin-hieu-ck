"""Offline import of Vietcap/SSI export into narrow presentation-only CSVs.
No vendor calls, no FA inputs modified. Refuses unknown schemas and duplicates.
"""
import argparse,csv,hashlib,io,json,re,zipfile
from pathlib import Path
from datetime import date
from decimal import Decimal,InvalidOperation

FILES={'Income Statement.csv':('quarterly.csv',('ticker','period_kind','year','quarter','public_date','isa3','isa22','isa20')),
       'Stock Metrics History.csv':('valuation.csv',('ticker','year_report','quarter_report','period_date','pe_ssi','pe_vietcap','pb_ssi','pb_vietcap'))}

def import_zip(source,out):
    source,out=Path(source),Path(out)
    if out.exists() and any(out.iterdir()):raise ValueError('Choose a new empty output folder; compare before replacing existing data.')
    payload={};counts={}
    with zipfile.ZipFile(source) as z:
        readme=z.read('README.md').decode('utf-8-sig')
        for phrase in ('Values are reported in VND','`isa3` | Doanh thu thuần','`isa22` | Lợi nhuận của Cổ đông của Công ty mẹ','pe_ssi, pe_vietcap, pb_ssi, pb_vietcap'):
            if phrase not in readme:raise ValueError('Source metadata not recognized: '+phrase)
        for orig,(dest,cols) in FILES.items():
            if z.getinfo(orig).file_size>80_000_000:raise ValueError('CSV exceeds size limit')
            raw=z.read(orig); reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
            if not set(cols)<=set(reader.fieldnames or []):raise ValueError('Schema mismatch: '+orig)
            seen=set();rows=[]
            for r in reader:
                if not re.fullmatch(r'[A-Z0-9]{1,12}',r['ticker']):raise ValueError('Bad ticker')
                if dest=='quarterly.csv':
                    if r['period_kind']!='QUARTER':continue
                    y,q=int(r['year']),int(r['quarter']);numeric=cols[5:]
                else:
                    y,q=int(r['year_report']),int(r['quarter_report']);numeric=cols[4:]
                    if q==5:continue
                if not 2000<=y<=2100 or q not in (1,2,3,4):raise ValueError('Bad reporting period')
                key=r['ticker'],y,q
                if key in seen:raise ValueError('Duplicate '+str(key))
                seen.add(key)
                row={k:r[k].strip() for k in cols}
                for k in numeric:
                    if row[k]:
                        try:v=Decimal(row[k])
                        except InvalidOperation:raise ValueError('Invalid numeric value '+k)
                        if not v.is_finite():raise ValueError('Non-finite value '+k)
                rows.append((key,row))
            buf=io.StringIO(newline='');w=csv.DictWriter(buf,fieldnames=cols,lineterminator='\n');w.writeheader();w.writerows(r for _,r in sorted(rows))
            payload[dest]=buf.getvalue();counts[dest]={'rows':len(rows),'symbols':len({k[0] for k,_ in rows}),'source_sha256':hashlib.sha256(raw).hexdigest()}
    out.mkdir(parents=True,exist_ok=True)
    for f,s in payload.items():(out/f).write_bytes(s.encode('utf-8'))
    meta={'source_file':source.name,'archive_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'source':'Vietcap; SSI bổ sung lịch sử chỉ số theo README','unit':'VND','scope':'Theo tệp xuất; chưa xác minh phạm vi hợp nhất từ BCTC gốc','files':counts}
    (out/'manifest.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return meta

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('zip');p.add_argument('output');a=p.parse_args();print(json.dumps(import_zip(a.zip,a.output),ensure_ascii=False))
