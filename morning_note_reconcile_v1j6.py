"""Reconcile same-session, same-scope evidence; never promote index-only statistics.
Evidence is explicit and source-linked. A complete bundle requires corroboration
of total and matched; deal is checked arithmetically from the same primary bundle.
"""
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urlsplit
import json,re

TAG='Đối soát đa nguồn · HOSE_ALL · '
TURN=('GT giao dịch HOSE','GT khớp lệnh HOSE','GT thỏa thuận HOSE')
FOREIGN='Khối ngoại HOSE'
PROVIDERS={'newninh.vn':'NewNinh Research','tin24h.vn':'Tin24h','vietnambiz.vn':'VietnamBiz','tinnhanhchungkhoan.vn':'Tin nhanh chứng khoán','congluan.vn':'Công Luận','vpbanks.com.vn':'VPBankS'}

def provider(url):
    p=urlsplit(url); host=(p.hostname or '').lower()
    if p.scheme!='https' or p.username or p.password:return None
    return next((name for domain,name in PROVIDERS.items() if host==domain or host.endswith('.'+domain)),None)

def number(x):
    n=Decimal(str(x))
    if not n.is_finite():raise ValueError('Nonfinite')
    return n

def valid(row,session,close):
    try:
        return (row['date']==str(session) and row['scope']=='HOSE_ALL' and row['unit']=='VND_BN' and row['source']==provider(row['url']) and row['source'] in PROVIDERS.values() and abs(number(row['close'])-number(close))<=Decimal('.01') and isinstance(row['values'],dict))
    except (KeyError,TypeError,ValueError,InvalidOperation):return False

def reconcile(rows,session,close):
    from morning_note_v1 import fmt
    good=[]
    for r in rows:
        if not valid(r,session,close):continue
        try:
            vals={k:number(x) for k,x in r['values'].items() if k in (*TURN,FOREIGN)}
            if any(vals[k]<0 for k in TURN if k in vals):continue
            if TURN[1] in vals and vals[TURN[1]]<=0:continue
            if TURN[0] in vals and TURN[1] in vals and TURN[2] not in vals:vals[TURN[2]]=vals[TURN[0]]-vals[TURN[1]]
            if TURN[2] in vals and vals[TURN[2]]<0:continue
            if all(k in vals for k in TURN) and abs(vals[TURN[0]]-vals[TURN[1]]-vals[TURN[2]])>Decimal('.1'):continue
            good.append((r,vals))
        except (ValueError,TypeError,InvalidOperation):continue
    def agree(a,b,k):return abs(a-b)<= (Decimal('1') if k==FOREIGN else max(abs(a),abs(b))*Decimal('.002'))
    def support(r,vals,k):return [(o,w) for o,w in good if o['source']!=r['source'] and k in w and agree(vals[k],w[k],k)]
    def conflicts(r,vals,k):return any(o['source']!=r['source'] and k in w and not agree(vals[k],w[k],k) for o,w in good)
    def source(r,others):return TAG+r['source']+' '+r['url']+' | '+ ' | '.join(sorted({o['source']+' '+o['url'] for o,_ in others}))
    # VPBankS preference, never mix numeric components between sources.
    good.sort(key=lambda x:x[0]['source']!='VPBankS')
    out=[]
    for r,vals in good:
        if not all(k in vals for k in TURN):continue
        a,b=support(r,vals,TURN[0]),support(r,vals,TURN[1])
        if not a or not b or any(conflicts(r,vals,k) for k in TURN):continue
        src=source(r,a+b);out.extend((k,fmt(float(vals[k]),2)+' tỷ',src) for k in TURN)
        out.append(('Tỷ trọng thỏa thuận',fmt(float(100*vals[TURN[2]]/vals[TURN[0]]),1)+'%',src));break
    for r,vals in good:
        if FOREIGN not in vals:continue
        a=support(r,vals,FOREIGN)
        if not a or conflicts(r,vals,FOREIGN):continue
        n=vals[FOREIGN];out.append((FOREIGN,('+' if n>0 else '')+fmt(float(n),2)+' tỷ',source(r,a)));break
    return out

def reviewed(session,root=None):
    if root is None:root=Path(__file__).resolve().parent/'data'/'min_morning_note'/'reconciliation_v1j6'
    p=Path(root)/(str(session)+'.json')
    if not p.is_file():return []
    doc=json.loads(p.read_text(encoding='utf-8'))
    if doc.get('schema')!=1 or doc.get('date')!=str(session):raise ValueError('Wrong reviewed evidence date')
    return doc['evidence']

def public_fetch(url,limit):
    from urllib.request import Request,urlopen
    if provider(url) not in ('NewNinh Research','Tin24h'):raise ValueError('Untrusted reference URL')
    with urlopen(Request(url,headers={'User-Agent':'MIN-Morning-Note/1.6','Accept':'text/html'}),timeout=15) as response:
        if response.geturl().rstrip('/')!=url.rstrip('/'):raise ValueError('Unexpected redirect')
        raw=response.read(limit+1)
    if len(raw)>limit:raise ValueError('Oversize reference')
    return raw

def live_rows(session,close,fetch=public_fetch):
    """Exact archived page only; no today's page or stale substitution."""
    from morning_note_v1 import fold
    from morning_note_recovery_v1j5 import _rows
    date_text=session.strftime('%d/%m/%Y'); day_text=session.strftime('%d/%m')
    urls=[('NewNinh Research',f'https://newninh.vn/reports/bao-cao-thi-truong-{session:%d-%m-%Y}'),('Tin24h',f'https://tin24h.vn/chung-khoan/thi-truong-hom-nay/{session:%d-%m-%Y}/')]
    out=[];errors=[]
    def vn(x):return number(x.replace('.','').replace(',','.'))
    for name,url in urls:
        try:
            text=fold(_rows(fetch(url,5_000_000).decode('utf-8-sig'))[0]);text=' '.join(text.split())
            if date_text not in text[:15000]:raise ValueError('Date missing')
            # Exact closing point in first part of article, not a historical row.
            point=('{:,.2f}'.format(float(close)).replace(',','X').replace('.',',').replace('X','.'))
            if point not in text[:15000]:raise ValueError('Close missing')
            vals={}
            if name=='NewNinh Research':
                m=re.search(r'gia tri khop lenh dat ([\d.,]+) ty dong[^.]{0,100}\.\s*cong them giao dich thoa thuan dat ([\d.,]+) ty dong,\s*tong gia tri giao dich toan san hose dat ([\d.,]+) ty dong',text)
                # Parentheses may contain periods in the number; bounded exact clause.
                if m:vals.update({TURN[1]:str(vn(m[1])),TURN[2]:str(vn(m[2])),TURN[0]:str(vn(m[3]))})
                m=re.search(r'rieng tren san hose, nha dau tu nuoc ngoai mua vao [\d.,]+ ty dong va ban ra [\d.,]+ ty dong \(mua rong \+?([\d.,]+) ty dong\)',text)
                if m:vals[FOREIGN]=str(vn(m[1]))
            else:
                m=re.search(r'thanh khoan khop lenh hose\s*([\d.,]+) ty',text[:15000]);n=re.search(r'khoi ngoai tren hose\s*(mua|ban) rong\s*([\d.,]+) ty',text[:15000])
                if m:vals[TURN[1]]=str(vn(m[1]))
                if n:vals[FOREIGN]=str(vn(n[2])*(1 if n[1]=='mua' else -1))
            if vals:out.append(dict(date=str(session),scope='HOSE_ALL',unit='VND_BN',source=name,url=url,close=close,values=vals))
            else:raise ValueError('No explicit fields')
        except Exception as e:errors.append(name+': '+type(e).__name__)
    return out,errors
