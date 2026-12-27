"""Offline research warehouse. No remote requests or production writes."""
import argparse,csv,hashlib,io,json,re,sqlite3,zipfile,calendar
from pathlib import Path
from datetime import date
from decimal import Decimal,InvalidOperation
from collections import Counter
from contextlib import closing
MAP=json.loads(Path(__file__).with_name('financial_mapping_v3318f3.json').read_text())
META=('ticker','period_kind','year','quarter','period_months','public_date')
EXTRA={'Income Statement.csv':['isa20'],'Balance Sheet.csv':[],'Cash Flow.csv':['cfa35','cfa36','cfa37','cfa38']}
SCHEMA='''CREATE TABLE IF NOT EXISTS reports(statement TEXT,ticker TEXT,period TEXT,published TEXT,vals TEXT,sha TEXT,PRIMARY KEY(statement,ticker,period)); CREATE INDEX IF NOT EXISTS by_ticker ON reports(ticker,period); CREATE TABLE IF NOT EXISTS undated(statement TEXT,ticker TEXT,period TEXT,vals TEXT,sha TEXT,PRIMARY KEY(statement,ticker,period)); CREATE TABLE IF NOT EXISTS imports(sha TEXT,asof TEXT,report TEXT,PRIMARY KEY(sha,asof)); CREATE TABLE IF NOT EXISTS conflicts(sha TEXT,statement TEXT,ticker TEXT,period TEXT,old TEXT,new TEXT);'''
def dump(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def cols(n):return sorted({v for x in MAP[n].values() for v in (x if isinstance(x,list) else [x])}|set(EXTRA[n]))
def number(v):
 if v is None or not v.strip():return None
 try:d=Decimal(v)
 except InvalidOperation as e:raise ValueError('number') from e
 if not d.is_finite() or abs(d)>Decimal('1e20'):raise ValueError('number')
 return '0' if not d else format(d.normalize(),'f')
def parse(r,n,asof):
 t=r['ticker'];y=int(r['year']);q=int(r['quarter'] or 0);m=int(r['period_months'] or 0);kind=r['period_kind']
 if not re.fullmatch(r'[A-Z0-9]{1,12}',t) or not 2000<=y<=asof.year:raise ValueError('identity')
 if kind=='YEAR' and q==0 and m in (0,5):p=f'{y}-FY';month=12
 elif kind=='QUARTER' and q in (1,2,3,4) and m in (0,q):p=f'{y}-Q{q}';month=q*3
 else:raise ValueError('period')
 end=date(y,month,calendar.monthrange(y,month)[1]); stamp=r['public_date'].strip()
 if end>asof:raise ValueError('period after asof')
 if stamp:
  d=date.fromisoformat(stamp[:10])
  if not end<=d<=asof or m==0:raise ValueError('publication date or vendor period code')
 else:d=None
 vals={k:number(r[k]) for k in cols(n)}
 if all(v is None for v in vals.values()):raise ValueError('no mapped data')
 return t,p,d.isoformat() if d else "",dump(vals)
def import_zip(source,db,asof):
 source=Path(source);db=Path(db);db.parent.mkdir(parents=True,exist_ok=True)
 with source.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
 report={'sha256':sha,'archive':source.name,'asof':asof.isoformat(),'unit':'VND','source':'Vietcap user CSV','scope':'25 mapped corporate metrics; consolidated scope and non-PHR cashflow basis unverified','tables':{},'reject_reasons':{}}
 with zipfile.ZipFile(source) as z, closing(sqlite3.connect(db,timeout=30)) as c, c:
  rd=z.read('README.md').decode('utf-8-sig')
  for text in ('Values are reported in VND','`isa3` | Doanh thu thuần','`isa22` | Lợi nhuận của Cổ đông của Công ty mẹ','`bsa53` | TỔNG CỘNG TÀI SẢN','`cfa18` | Lưu chuyển tiền tệ ròng'):
   if text not in rd:raise ValueError('source metadata '+text)
  c.executescript(SCHEMA);c.execute('BEGIN IMMEDIATE')
  previous=c.execute('SELECT report FROM imports WHERE sha=? AND asof=?',(sha,asof.isoformat())).fetchone()
  if previous:return dict(json.loads(previous[0]),status='ALREADY_IMPORTED')
  for n in MAP:
   count=Counter();reasons=Counter();seen={};blocked=set();symbols=set()
   if z.getinfo(n).file_size>250_000_000:raise ValueError('CSV too large')
   with z.open(n) as f:
    r=csv.DictReader(io.TextIOWrapper(f,encoding='utf-8-sig',newline=''))
    if not set(META+tuple(cols(n)))<=set(r.fieldnames or []) or len(set(r.fieldnames))!=len(r.fieldnames):raise ValueError('schema '+n)
    for row in r:
     count['input']+=1
     try:t,p,d,v=parse(row,n,asof)
     except (ValueError,TypeError,KeyError,OverflowError) as e:count['rejected']+=1;reasons[str(e)]+=1;continue
     key=(t,p);item=(d,v)
     if key in seen:
      if seen[key]!=item:blocked.add(key);count['source_conflict']+=1;c.execute('INSERT INTO conflicts VALUES(?,?,?,?,?,?)',(sha,n,t,p,dump(seen[key]),dump(item)))
      else:count['duplicate']+=1
     else:seen[key]=item
   for (t,p),(d,v) in seen.items():
    if (t,p) in blocked:count['quarantined_keys']+=1;continue
    if not d:
     old=c.execute('SELECT vals FROM undated WHERE statement=? AND ticker=? AND period=?',(n,t,p)).fetchone()
     if old is None:c.execute('INSERT INTO undated VALUES(?,?,?,?,?)',(n,t,p,v,sha));count['undated_inserted']+=1
     elif old==(v,):count['undated_unchanged']+=1
     else:count['existing_conflict']+=1;c.execute('INSERT INTO conflicts VALUES(?,?,?,?,?,?)',(sha,n,t,p,dump(old),v))
     continue
    old=c.execute('SELECT published,vals FROM reports WHERE statement=? AND ticker=? AND period=?',(n,t,p)).fetchone()
    if old is None:c.execute('INSERT INTO reports VALUES(?,?,?,?,?,?)',(n,t,p,d,v,sha));count['inserted']+=1;symbols.add(t)
    elif old==(d,v):count['unchanged']+=1;symbols.add(t)
    else:
     count['existing_conflict']+=1;c.execute('INSERT INTO conflicts VALUES(?,?,?,?,?,?)',(sha,n,t,p,dump(old),dump((d,v))))
   report['tables'][n]=dict(count,accepted_symbols=len(symbols));report['reject_reasons'][n]=dict(reasons)
  report['warehouse']={'reports':c.execute('SELECT count(*) FROM reports').fetchone()[0],'symbols':c.execute('SELECT count(DISTINCT ticker) FROM reports').fetchone()[0],'conflicts':c.execute('SELECT count(*) FROM conflicts').fetchone()[0],'undated':c.execute('SELECT count(*) FROM undated').fetchone()[0]}
  c.execute('INSERT INTO imports VALUES(?,?,?)',(sha,asof.isoformat(),dump(report)))
 return report

def series(db,ticker,asof):
 if not re.fullmatch(r'[A-Z0-9]{1,12}',ticker):raise ValueError('ticker')
 out={k:{} for m in MAP.values() for k in m};dates={k:{} for k in out}
 with closing(sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro',uri=True)) as c:
  for n,p,d,v in c.execute('SELECT statement,period,published,vals FROM reports WHERE ticker=? AND published<=? ORDER BY period',(ticker,asof.isoformat())):
   vals=json.loads(v)
   for k,codes in MAP[n].items():
    parts=[vals[x] for x in (codes if isinstance(codes,list) else [codes])]
    if any(x is None for x in parts):continue
    out[k][p]=str(sum(Decimal(x) for x in parts));dates[k][p]=d
 return out,dates

def compare_phr(db,baseline,asof):
 b=json.loads(Path(baseline).read_text(encoding='utf-8'));a,d=series(db,'PHR',asof);errors=[];matched=0
 if b['ticker']!='PHR' or b['unit']!='VND' or set(b['values'])!=set(a):raise ValueError('baseline identity')
 for k,periods in b['values'].items():
  for p,v in periods.items():
   if p not in a[k] or Decimal(a[k][p])!=Decimal(v) or d[k][p]!=b['public_dates'][k][p]:errors.append([k,p,a[k].get(p),v,d[k].get(p),b['public_dates'][k][p]])
   else:matched+=1
 return {'matched':matched,'mismatches':errors,'status':'PASS' if not errors and matched==275 else 'FAIL'}

def main():
 p=argparse.ArgumentParser();p.add_argument('archive');p.add_argument('db');p.add_argument('--asof',required=True);p.add_argument('--baseline',required=True);p.add_argument('--report',required=True);a=p.parse_args();asof=date.fromisoformat(a.asof)
 r=import_zip(a.archive,a.db,asof);r['phr_comparison']=compare_phr(a.db,a.baseline,asof);Path(a.report).write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(r,ensure_ascii=False,indent=2));return 0 if r['phr_comparison']['status']=='PASS' else 2
if __name__=='__main__':raise SystemExit(main())
