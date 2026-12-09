"""Discover only public report links; metadata not approved, no full-document redistribution."""
import re, hashlib
from urllib.parse import urljoin,urlsplit
import research_collect_v3054 as C
SOURCES=(('MBS','https://www.mbs.com.vn/bao-cao-phan-tich-co-phieu/','mbs.com.vn'),('BSC','https://www.bsc.com.vn/trung-tam-bao-cao-phan-tich/','bsc.com.vn'))
def discover(raw,index,broker,domain,codes):
    p=C.old.Links();p.feed(raw.decode('utf-8','replace'));out={}
    for h,t in p.links:
        u=urljoin(index,h).split('#')[0];path=urlsplit(u).path
        if not C.old.allowed(u,domain):continue
        if broker=='MBS':m=re.match(r'^\s*([A-Z0-9]{2,6})\s*[-–—]\s*(?:BCPT|Báo cáo|Analyst meeting|Tổng hợp)',t,re.I);valid=bool(re.match(r'^/[a-z0-9]+-',path,re.I))
        else:m=re.match(r'^\s*X-(?:Stock|Alpha|Point)\s*\|\s*([A-Z0-9]{2,6})\b',t,re.I);valid=path.startswith('/bao-cao/')
        if not m or not valid or m[1].upper() not in codes:continue
        code=m[1].upper();out[u]=dict(symbol=code,broker=broker,url=u,title=' '.join(t.split())[:240],sha256=hashlib.sha256((u+'\n'+t).encode()).hexdigest(),scoped=False,quality='metadata_only',reason='original_not_reviewed',report_date=None,target_vnd=None,evidence=[],pdf_read=[],reviewed=False,status='pending_review')
    return list(out.values())
def collect(codes,selected=()):
    out=[];audit=[];robots={}
    for broker,index,domain in SOURCES:
        s=dict(source=broker,discovered=0,read=0,scoped=0,pdf_read=0,errors=[],status='metadata_only');audit.append(s)
        try:
            raw,_,final=C.fetch(index,domain,robots);rows=discover(raw,final,broker,domain,codes);rows=[r for r in rows if not selected or r['symbol'] in selected][:35];s['discovered']=len(rows);s['read']=len(rows);out+=rows
        except Exception as e:s['errors'].append({'url':index,'error':type(e).__name__+': '+str(e)[:150]})
    return out,audit
