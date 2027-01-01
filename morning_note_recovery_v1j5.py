"""Exact-session recovery. Public source adapters, never rewrite the shared EOD warehouse.
VPBankS wins among comparable reference sources; official HOSE evidence wins over references.
Unverified scopes, ambiguous values and missing dates cannot pass the final gate.
"""
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
import re
from copy import deepcopy
from urllib.request import Request, urlopen

import morning_note_twostage_v1j2 as v

TURN=v.REQUIRED[1:4]
EXTRA=('Tỷ trọng thỏa thuận','Khớp lệnh so phiên trước','Khớp lệnh so TB20','Đối chiếu tổng GTGD','Phạm vi GTGD đối chiếu')
BREADTH=('Độ rộng HOSE','Trần/sàn HOSE')
FOREIGN=('Khối ngoại HOSE','Mã mua ròng nổi bật','Mã bán ròng nổi bật')
PROP=('Tự doanh HOSE',)


def rank(source):
    if 'HOSE · Bảng giao dịch toàn thị trường' in source or source.startswith('HOSE · báo cáo tự doanh cổ phiếu'):return 50
    if source.startswith('Đối soát đa nguồn · HOSE_ALL · '):return 44
    if source.startswith('VPBankS'):return 40
    if 'chi tiết chưa khớp tổng' in source or 'tham khảo' in source.casefold():return 5
    if source.startswith('HOSE'):return 45
    return 20


def merge(old,new,day):
    """Join complementary groups, never individual turnover components or wrong-day facts."""
    expected=str(v.expected_vn(day))
    def exact(p):return p.get('session')==expected and all(p.get('quotes',{}).get(k,{}).get('day')==expected for k in ('VNINDEX','VN30'))
    if not exact(new):return old
    if not exact(old):return new
    if any(abs(old['quotes'][k]['price']-new['quotes'][k]['price'])>.02 for k in ('VNINDEX','VN30')):raise ValueError('Conflicting exact-session index closes')
    result=deepcopy(old);a={x[0]:list(x) for x in old.get('facts',[])};b={x[0]:list(x) for x in new.get('facts',[])}
    for core,related in ((TURN,EXTRA),(BREADTH[:1],BREADTH[1:]),(FOREIGN[:1],FOREIGN[1:]),(PROP,())):
        if not all(k in b for k in core):continue
        existing=all(k in a for k in core)
        # Entire liquidity bundle must have coherent provenance and arithmetic.
        if core==TURN:
            try:
                nums=[Decimal(b[k][1].removesuffix(' tỷ').replace('.','').replace(',','.')) for k in core]
                if len({b[k][2] for k in core})!=1 or abs(nums[0]-nums[1]-nums[2])>Decimal('.16') or nums[1]<=0 or nums[2]<0:continue
            except Exception:continue
        if existing and min(rank(b[k][2]) for k in core)<min(rank(a[k][2]) for k in core):continue
        if existing and all(a[k]==b[k] for k in core):
            for k in related:
                if k in b and k not in a:a[k]=b[k]
            continue
        for k in (*core,*related):a.pop(k,None)
        for k in (*core,*related):
            if k in b:a[k]=b[k]
    result['facts']=list(a.values()) if a!={x[0]:list(x) for x in old.get('facts',[])} else deepcopy(old.get('facts',[]))
    return result


def _rows(html):
    from morning_note_research_v1d import Tree
    t=Tree();t.feed(html)
    return t.root.text(),[[c.text() for c in n.parts if getattr(c,'tag',None) in ('td','th')] for n in t.root.nodes() if n.tag=='tr']


def eng(s):
    if not re.fullmatch(r'[+-]?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?',s.strip()):raise ValueError('Invalid English amount')
    return Decimal(s.replace(',',''))


def hose_summary(html,session,close,url):
    """Observed bilingual HOSE Trading Summary, not the VNINDEX turnover row."""
    from morning_note_v1 import fold,fmt
    from hose_report_daily import safe_url
    from urllib.parse import urlsplit
    safe_url(url)
    if not re.search(r'/hose-\d+/hose-diem-tin-giao-dich-ngay-'+session.strftime('%d%m%Y')+r'\.chn$',urlsplit(url).path):raise ValueError('Wrong report URL/date')
    text,rows=_rows(html);text=fold(text)
    if not all(x in text for x in ('tong hop thong tin giao dich','trading summary','giao dich toan thi truong','trading total','foreigner trading','trading val. (bil. dongs)')) or not re.search(r'date:\s*'+session.strftime('%d/%m/%Y'),text):raise ValueError('Missing exact report identity/scope')
    def one(pred):
        a=[r for r in rows if r and pred(r)]
        if len(a)!=1:raise ValueError('Missing/ambiguous trading row')
        return a[0]
    idx=one(lambda r:r[0].strip().upper()=='VNINDEX' and len(r)==5)
    if abs(eng(idx[1])-Decimal(str(close)))>Decimal('.02'):raise ValueError('Index close mismatch')
    vals=[];vols=[]
    for label in ('tong','khop lenh','thoa thuan'):
        row=one(lambda r:len(r)==3 and fold(r[0]).strip()==label)
        vols.append(eng(row[1]));vals.append(eng(row[2]))
    total,matched,deal=vals
    if total!=matched+deal or vols[0]!=vols[1]+vols[2] or matched<=0 or deal<0 or min(vols)<0:raise ValueError('Trading total mismatch')
    src='HOSE · Bảng giao dịch toàn thị trường · '+url
    out=[(k,fmt(float(x),2)+' tỷ',src) for k,x in zip(TURN,vals)]+[('Tỷ trọng thỏa thuận',fmt(float(deal/total*100),1)+'%',src)]
    # Explicit aggregate foreign row: buy, %, sell, %, net (VND billion).
    row=one(lambda r:len(r)==6 and 'trading val.' in fold(r[0]) and 'ty dong' in fold(r[0]))
    buy,sell,net=eng(row[1]),eng(row[3]),eng(row[5])
    if min(buy,sell)<0 or abs(buy-sell-net)>1 or max(buy,sell)>total:raise ValueError('Foreign total mismatch')
    out.append(('Khối ngoại HOSE',('+' if net>0 else '')+fmt(float(net),2)+' tỷ',src))
    return out


def vp_facts(text,session,close,url):
    """Conservative explicit HOSE labels from VPBankS; no inference from ambiguous index tables.
    Caller verifies cover date/type and public URL. Amounts must state units and date.
    """
    from morning_note_v1 import fold,fmt
    from morning_note_research_v1e import vp_url
    from listing_transfer_20261228 import max_hose_count
    if not vp_url(url):raise ValueError('Untrusted VPBankS URL')
    t=fold(text)
    d=session.strftime('%d/%m/%Y')
    if not re.search(r'(?:phien|ngay)\s*'+re.escape(d),t):return []
    m=re.findall(r'vn[- ]?index\s*[: ]\s*([\d.,]+)\s*diem',t)
    def vn(s):return Decimal(s.replace('.','').replace(',','.')) if ',' in s or re.fullmatch(r'\d{1,3}(?:\.\d{3})+',s) else Decimal(s)
    if not m or any(abs(vn(x)-Decimal(str(close)))>Decimal('.02') for x in m):return []
    src='VPBankS · tham khảo cùng phiên · '+url
    out=[]
    m=re.findall(r'do rong hose\s*[: ]\s*(\d+)\s*(?:ma )?tang\s*[,;·]\s*(\d+)\s*(?:ma )?giam\s*[,;·]\s*(\d+)\s*(?:ma )?dung gia',t)
    if len(set(m))==1:
        a,b,c=map(int,m[0])
        if 200<=a+b+c<=max_hose_count(str(session)):out.append((BREADTH[0],f'{a} tăng · {b} giảm · {c} đứng giá',src))
    # Only explicit whole-exchange scope; never treat a VN-Index table as total HOSE.
    def val(label):
        a=set(re.findall(label+r'\s*[: ]\s*([\d.,]+)\s*ty dong',t))
        return vn(a.pop()) if len(a)==1 else None
    a,b,c=(val(x) for x in ('tong gtgd toan hose','gtgd khop lenh hose','gtgd thoa thuan hose'))
    if None not in (a,b,c) and b>0 and c>=0 and abs(a-b-c)<=Decimal('.1'):
        out.extend((k,fmt(float(x),2)+' tỷ',src) for k,x in zip(TURN,(a,b,c)))
        out.append(('Tỷ trọng thỏa thuận',fmt(float(100*c/a),1)+'%',src))
    for k,label in ((FOREIGN[0],'khoi ngoai hose'),(PROP[0],'tu doanh hose')):
        a=set(re.findall(label+r'\s*[: ]\s*(mua|ban) rong\s+([\d.,]+)\s*ty dong',t))
        if len(a)==1:
            direction,n=a.pop();out.append((k,('+' if direction=='mua' else '-')+fmt(float(vn(n)),2)+' tỷ',src))
    return out


def vp_fetch(day,session,close):
    from morning_note_research_v1i2 import targets,cover_date
    from morning_note_research_v1f import pdf_bytes
    import pymupdf
    out=[]
    for kind,d,url in targets(day,session):
        # At night never fetch tomorrow's issue. Morning report must describe prior VN session.
        now=datetime.now(v.VN)
        if kind=='Morning Brief' and (now.date()<day or now.time()<v.morning_time(day)):continue
        try:
            raw=pdf_bytes('VPBankS Research',url)
            if cover_date(raw,kind)!=d:continue
            with pymupdf.open(stream=raw,filetype='pdf') as doc:
                text='\n'.join(p.get_text(sort=True) for p in doc[:min(len(doc),3)])
            facts=vp_facts(text,session,close,url)
            if facts:out.extend(facts)
            if kind=='Morning Brief' and facts:break
        except Exception:continue
    # Ambiguity across reports is kept out of automatic recovery.
    return [x for x in out if len({y[1] for y in out if y[0]==x[0]})==1 and out.index(x)==next(i for i,y in enumerate(out) if y[0]==x[0])]


def recover(selected,day,*,vp=vp_fetch,fetch=None):
    from morning_note_v1 import fmt
    from hose_report_daily import LIST,get,links,report_page,report_pdf,parse_pdf
    from hose_breadth_daily import url_for,parse_archive
    if selected.get('session')!=str(v.expected_vn(day)):return selected,{'state':'missing_index'}
    session=date.fromisoformat(selected['session']);close=selected['quotes']['VNINDEX']['price'];reference_fetch=fetch;fetch=fetch or get
    errors=[]; evidence=list(selected.get('facts',[])); result=deepcopy(selected)
    def add(facts):
        nonlocal result
        evidence.extend(facts)
        result=merge(result,{**selected,'facts':facts},day)
    def need(key):return not any(x[0]==key for x in result['facts'])
    vp_rows=[]
    try:
        vp_rows=vp(day,session,close);add(vp_rows)
    except Exception as e:errors.append('VPBankS: '+type(e).__name__)
    page=None
    try:page=fetch(LIST,5_000_000).decode('utf-8-sig')
    except Exception as e:errors.append('HOSE listing: '+type(e).__name__)
    if page:
        try:
            suffix=session.strftime('%d%m%Y'); urls=[u for u in links(page,LIST) if re.search(r'/hose-\d+/hose-diem-tin-giao-dich-ngay-'+suffix+r'\.chn$',u)]
            if len(urls)!=1:raise ValueError('Missing exact summary')
            add(hose_summary(fetch(urls[0],5_000_000).decode('utf8'),session,close,urls[0]))
        except Exception as e:errors.append('HOSE summary: '+str(e)[:100])
        if need(PROP[0]) or any(x[0]==PROP[0] and rank(x[2])<50 for x in result['facts']):
            try:
                article=report_page(page,str(session));url=report_pdf(fetch(article,5_000_000).decode('utf8'),article,str(session));p=parse_pdf(fetch(url,20_000_000),str(session),url)
                n=p['net']/1e9;add([(PROP[0],('+' if n>0 else '')+fmt(n,2)+' tỷ',p['source']+' · '+url)])
            except Exception as e:errors.append('HOSE proprietary: '+str(e)[:100])
    if need(BREADTH[0]):
        try:
            url=url_for(str(session));req=Request(url,headers={'User-Agent':'MIN-TRADING-EOD/1.7','Accept':'text/html'})
            with urlopen(req,timeout=12) as response:
                if response.geturl().rstrip('/')!=url.rstrip('/'):raise ValueError('redirected archive')
                raw=response.read(4_000_001)
                if len(raw)>4_000_000:raise ValueError('archive too large')
            b=parse_archive(raw.decode('utf8'),str(session),close)
            add([(BREADTH[0],f"{b['up']} tăng · {b['down']} giảm · {b['flat']} đứng giá",b['source']+' · '+url),(BREADTH[1],f"{b['ceiling']} trần · {b['floor']} sàn",b['source']+' · '+url)])
        except Exception as e:errors.append('Breadth: '+str(e)[:100])
    if any(need(k) for k in TURN+FOREIGN[:1]):
        try:
            from morning_note_v1i import with_liquidity,with_foreign
            import tempfile
            with tempfile.TemporaryDirectory() as td:
                add(with_foreign(with_liquidity([],session,close,allow_fetch=True),session,Path(td),allow_fetch=True,close=close))
        except Exception as e:errors.append('Fallback: '+type(e).__name__)
    # Cross-source evidence is distinct from the official-HOSE adapter.
    from morning_note_reconcile_v1j6 import reconcile,reviewed,live_rows,provider
    reconciliation_evidence=[]
    if v.market_errors(result,day):
        try:
            rows=reviewed(session)
            # Reviewed data avoids repeating the same network requests on the known date.
            if not rows:
                rows,issues=live_rows(session,close,reference_fetch) if reference_fetch else live_rows(session,close);errors.extend(issues)
            # VPBankS explicit-scope facts were checked by vp_facts; keep each report separate.
            for src in set(x[2] for x in vp_rows):
                url=src.rsplit(' · ',1)[-1]
                if provider(url)!='VPBankS':continue
                vals={k:str(Decimal(x[:-3].replace('.','').replace(',','.'))) for k,x,s in vp_rows if s==src and k in (*TURN,FOREIGN[0]) and x.endswith(' tỷ')}
                rows.insert(0,dict(date=str(session),scope='HOSE_ALL',unit='VND_BN',source='VPBankS',url=url,close=close,values=vals))
            reconciliation_evidence=rows
            add(reconcile(rows,session,close))
        except Exception as exc:errors.append('V1J6 reconcile: '+type(exc).__name__)
    return result,{'state':'checked','errors':errors,'facts':result['facts'],'candidates':evidence,'reconciliation_evidence':reconciliation_evidence,'session':str(session)}
