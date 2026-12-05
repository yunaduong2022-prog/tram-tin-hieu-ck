"""HOSE proprietary-stock report, via CafeF published document.
Strict date, source and per-column reconciliation; failure preserves previous data.
PDF extraction is optional (PyMuPDF in collector environment only).
"""
import argparse
import datetime as dt
import html
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen
from cafef_market_daily import latest_session, VN

LIST='https://cafef.vn/du-lieu/tin-doanh-nghiep/hose/event.chn'
HOSTS={'cafef.vn','s.cafef.vn','cafefnew.mediacdn.vn','cafefcdn.com'}

def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFD',s.lower().replace('đ','d')) if unicodedata.category(c)!='Mn')

def safe_url(url):
    u=urlsplit(url)
    if u.scheme!='https' or u.hostname not in HOSTS or u.username or u.password: raise ValueError('untrusted report URL')
    return url

def get(url,limit):
    req=Request(safe_url(url),headers={'User-Agent':'MIN-TRADING-EOD/1.5','Accept':'*/*'})
    with urlopen(req,timeout=25) as r:
        safe_url(r.geturl()); data=r.read(limit+1)
    if len(data)>limit: raise ValueError('response too large')
    return data

class Links(HTMLParser):
    def __init__(self): super().__init__(); self.links=[]
    def handle_starttag(self,tag,attrs):
        if tag=='a':
            a=dict(attrs); u=a.get('href')
            if u: self.links.append(u)

def links(page,base):
    p=Links();p.feed(page)
    out=[]
    for href in p.links:
        try: out.append(safe_url(urljoin(base,href)))
        except ValueError: pass
    return list(dict.fromkeys(out))

def report_page(page,day):
    suffix=dt.date.fromisoformat(day).strftime('%d%m%Y')
    matches=[u for u in links(page,LIST) if re.search(r'/du-lieu/hose-\d+/hose-thong-ke-giao-dich-tu-doanh-ngay-'+suffix+r'\.chn$',urlsplit(u).path,re.I)]
    if len(matches)!=1: raise ValueError('report article missing or ambiguous')
    return matches[0]

def report_pdf(page,base,day):
    suffix=dt.date.fromisoformat(day).strftime('%d-%m-%Y')
    matches=[u for u in links(page,base) if 'thong-ke-giao-dich-tu-doanh' in urlsplit(u).path.lower() and suffix in urlsplit(u).path and urlsplit(u).path.lower().endswith('.pdf')]
    if len(matches)!=1: raise ValueError('report PDF missing or ambiguous')
    return matches[0]

def amount(s):
    s=s.strip()
    if not s: return 0
    if not re.fullmatch(r'(?:\d+|\d{1,3}(?:,\d{3})+)',s): raise ValueError('invalid PDF amount')
    return int(s.replace(',',''))

def summarize(day, rows, totals, url):
    # Values in the source PDF are thousands of VND. Keep integers; allow at most 1 thousand per row for column rounding.
    if len(totals)!=4 or not 1<=len(rows)<=1000: raise ValueError('unexpected report shape')
    seen=set(); sums=[0]*4; ranks=[]; detail_rows=[]
    for idx,(symbol,*values) in enumerate(rows,1):
        if not re.fullmatch(r'[A-Z][A-Z0-9]{2}',symbol) or symbol in seen or len(values)!=4 or any(type(x)!=int or x<0 for x in values): raise ValueError('invalid or duplicate symbol')
        seen.add(symbol)
        for j,v in enumerate(values): sums[j]+=v
        ranks.append(dict(symbol=symbol,net=(values[0]-values[1]+values[2]-values[3])*1000))
        detail_rows.append(dict(symbol=symbol,buy=(values[0]+values[2])*1000,sell=(values[1]+values[3])*1000,net=(values[0]-values[1]+values[2]-values[3])*1000))
    # Very tight bound: at most one 1,000 VND rounding unit per row, per column.
    if any(type(t)!=int or t<0 or abs(t-s)>len(rows) for t,s in zip(totals,sums)): raise ValueError('report columns do not reconcile')
    buy=(totals[0]+totals[2])*1000;sell=(totals[1]+totals[3])*1000
    return dict(schema=1,date=day,market='HOSE',source='HOSE · báo cáo tự doanh cổ phiếu',source_url=safe_url(url),buy=buy,sell=sell,net=buy-sell,detail_count=len(rows),detail_rows=detail_rows,detail_valid=True,detail_reconciled=True,rounding_delta_vnd=[(s-t)*1000 for s,t in zip(sums,totals)],matched_buy=totals[0]*1000,matched_sell=totals[1]*1000,deal_buy=totals[2]*1000,deal_sell=totals[3]*1000,top_buy=[r for r in sorted(ranks,key=lambda r:(-r['net'],r['symbol'])) if r['net']>0][:3],top_sell=[r for r in sorted(ranks,key=lambda r:(r['net'],r['symbol'])) if r['net']<0][:3])

# Column positions verified visually against report 04/12/2026. Normalize to page width.
# Refuse layout changes via sequence and column-total checks. Blank cells = zero.
BOUNDS=[.027,.067,.141,.236,.331,.425,.520,.614,.709,.804,.899]
def row_cells(words,width):
    bands=[]
    for w in sorted(words,key=lambda w:((w[1]+w[3])/2,w[0])):
        y=(w[1]+w[3])/2
        if not bands or abs(y-bands[-1][0])>2.5: bands.append((y,[w]))
        else: bands[-1][1].append(w)
    for _,line in bands:
        cells=['']*10
        for w in sorted(line,key=lambda w:w[0]):
            x=(w[0]+w[2])/2/width
            for j,(lo,hi) in enumerate(zip(BOUNDS,BOUNDS[1:])):
                if lo<=x<hi: cells[j]+=(' ' if cells[j] else '')+w[4];break
        yield cells

def parse_pdf(data,day,url):
    import fitz
    rows=[]; totals=None; stop=False
    with fitz.open(stream=data,filetype='pdf') as doc:
        if len(doc)<1 or len(doc)>100: raise ValueError('unexpected PDF page count')
        for page in doc:
            text=norm(page.get_text())
            if page.number==0:
                if 'ket qua giao dich tu doanh (co phieu)' not in ' '.join(text.split()) or dt.date.fromisoformat(day).strftime('%d/%m/%Y') not in text: raise ValueError('wrong report date or section')
            elif 'ket qua giao dich tu doanh' in ' '.join(text.split()): break
            for c in row_cells(page.get_text('words'),page.rect.width):
                if 'total' in norm(' '.join(c[:2])):
                    if totals is not None: stop=True;break
                    totals=[amount(c[i]) for i in (4,5,8,9)];continue
                if totals is None: continue
                if not re.fullmatch(r'\d+',c[0]) or not re.fullmatch(r'[A-Z][A-Z0-9]{2}',c[1]): continue
                if int(c[0])!=len(rows)+1: raise ValueError('report row sequence broken')
                # Parse all numeric cells, including volumes; invalid tokens fail closed.
                for i in range(2,10): amount(c[i])
                rows.append((c[1],*[amount(c[i]) for i in (4,5,8,9)]))
            if stop: break
    if totals is None: raise ValueError('report total missing')
    return summarize(day,rows,totals,url)

def load_report(data_dir,day):
    try:
        day=dt.date.fromisoformat(str(day)).isoformat();p=Path(data_dir)/'hose_proprietary_daily'/f'{day}.json'
        x=json.loads(p.read_text(encoding='utf-8-sig'))
        if x['schema']!=1 or x['date']!=day or x['market']!='HOSE' or x['detail_reconciled'] is not True or x['detail_valid'] is not True: return None
        safe_url(x['source_url'])
        if not 1<=x['detail_count']<=1000 or any(type(x[k])!=int or x[k]<0 for k in ('buy','sell','matched_buy','matched_sell','deal_buy','deal_sell')): return None
        if x['buy']!=x['matched_buy']+x['deal_buy'] or x['sell']!=x['matched_sell']+x['deal_sell'] or x['net']!=x['buy']-x['sell']: return None
        for key,sign in [('top_buy',1),('top_sell',-1)]:
            if len(x[key])>3 or any(not re.fullmatch(r'[A-Z][A-Z0-9]{2}',r['symbol']) or type(r['net'])!=int or sign*r['net']<=0 for r in x[key]): return None
        return x
    except (OSError,ValueError,TypeError,KeyError,AttributeError): return None

def save(repo,x):
    p=Path(repo)/'data'/'hose_proprietary_daily'/f'{x["date"]}.json';p.parent.mkdir(parents=True,exist_ok=True)
    t=p.with_suffix('.tmp');t.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');t.replace(p)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--repo',default='.');ap.add_argument('--date');ap.add_argument('--article');a=ap.parse_args()
    day=a.date or latest_session(a.repo);now=dt.datetime.now(VN);date=dt.date.fromisoformat(day)
    if date>now.date() or (date==now.date() and now.hour<17): raise SystemExit('session not final')
    try:
        article=a.article or report_page(get(LIST,5_000_000).decode('utf-8-sig'),day)
        pdf=report_pdf(get(article,5_000_000).decode('utf-8-sig'),article,day)
        x=parse_pdf(get(pdf,20_000_000),day,pdf);save(a.repo,x);print('HOSE REPORT OK',day,x['detail_count'],x['net'])
    except Exception as exc:
        print('HOSE REPORT NOT VERIFIED:',type(exc).__name__,str(exc)[:160]);raise SystemExit(2)
if __name__=='__main__':main()
