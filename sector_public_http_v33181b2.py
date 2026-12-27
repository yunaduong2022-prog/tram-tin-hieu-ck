"""MIN B1 read-only public source diagnostics; no authentication, no production writes."""
import socket, http.client
import argparse, collections, datetime as dt, hashlib, json, re, time, unicodedata, urllib.request, urllib.error, urllib.parse, zipfile
from pathlib import Path
from html.parser import HTMLParser
ICT=dt.timezone(dt.timedelta(hours=7))
SSI='https://iboard-query.ssi.com.vn/stock/stock-info'
VCI='https://iq.vietcap.com.vn/api/iq-insight-service/v2/company/search-bar?language=1'
VCI_LIST='https://trading.vietcap.com.vn/api/price/symbols/getAll'
MAX=12*1024*1024
def now(): return dt.datetime.now(ICT).isoformat(timespec='seconds')
def txt(x): return str(x).strip() if isinstance(x,(str,int)) and not isinstance(x,bool) else ''
def sym(x):
    s=txt(x).upper(); return s if re.fullmatch(r'[A-Z0-9]{3,10}',s) else ''
def board(x):
    s=txt(x).upper(); return {'HSX':'HOSE','HOSE':'HOSE','HNX':'HNX','UPCOM':'UPCOM','UPCO M':'UPCOM'}.get(s,'')
def rows(obj):
    if isinstance(obj,list): return obj
    if isinstance(obj,dict) and isinstance(obj.get('data'),list):
        if obj.get('success') is False or obj.get('Success') is False: return []
        return obj['data']
    return []
def schema(x):
    rr=rows(x); return {'root_type':type(x).__name__,'root_keys':sorted(x)[:50] if isinstance(x,dict) else [],'row_count':len(rr),'row_keys':sorted({str(k) for r in rr[:20] if isinstance(r,dict) for k in r})[:80], 'pagination':{k:x[k] for k in ('total','totalCount','totalElements','size','page','totalPages') if isinstance(x,dict) and isinstance(x.get(k),int)}}
def listing(obj,src):
    types=collections.Counter(); seen=collections.defaultdict(set); unknown=0
    for r in rows(obj):
        if not isinstance(r,dict): continue
        t=txt(r.get('type')).lower(); types[t or '(missing)']+=1
        s=sym(r.get('symbol') or r.get('code')); b=board(r.get('exchange') or r.get('board'))
        if t not in ({'s'} if src=='SSI' else {'stock'}): continue
        if not s or not b: unknown+=1; continue
        seen[s].add(b)
    return {s:next(iter(b)) for s,b in seen.items() if len(b)==1}, {s:sorted(b) for s,b in seen.items() if len(b)>1},dict(types),unknown

def icb_rows(obj):
    found=collections.defaultdict(set)
    for r in rows(obj):
        if not isinstance(r,dict): continue
        s=sym(r.get('code')); lv=[]
        for i in range(1,5):
            a=r.get('icbLv'+str(i));
            if isinstance(a,dict) and txt(a.get('code')) and txt(a.get('name')): lv.append((i,txt(a['code']),txt(a['name'])))
        if s and lv: found[s].add(tuple(lv))
    return {s:next(iter(v)) for s,v in found.items() if len(v)==1},sorted(s for s,v in found.items() if len(v)>1)

class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if urllib.parse.urlsplit(newurl).scheme!='https' or urllib.parse.urlsplit(newurl).hostname!=urllib.parse.urlsplit(req.full_url).hostname:
            raise urllib.error.HTTPError(req.full_url,code,'redirect blocked',headers,fp)
        return super().redirect_request(req,fp,code,msg,headers,newurl)
class Probe:
    def __init__(self,timeout=12): self.timeout=timeout; self.events=[]; self.blocked=set(); self.opener=urllib.request.build_opener(SafeRedirect())
    def get(self,name,url):
        # B27 bounded retries for transient transport/server failures only.
        # Never retry authorization/rate-limit blocks or bypass redirect guards.
        for attempt in range(1,4):
            x=self._get_once(name,url)
            e=self.events[-1]; e['attempt']=attempt
            transient=(e['status']=='HTTP_ERROR' and e.get('http_status') in (408,500,502,503,504)) or e.get('retryable_transport',False)
            if x is not None and not rows(x) and (isinstance(x,list) or isinstance(x,dict) and isinstance(x.get('data'),list)):
                e['status']='EMPTY_OR_UNSUCCESSFUL_ROWS'
                transient=True
            if x is not None and not (isinstance(x,list) or isinstance(x,dict) and isinstance(x.get('data'),list)):
                e['status']='UNRECOGNIZED_ROW_SCHEMA'
            if not transient or attempt==3: return x
            time.sleep(attempt)
    def _get_once(self,name,url):
        host=urllib.parse.urlsplit(url).hostname; e={'name':name,'url':url,'observed_at':now()}; self.events.append(e)
        if host in self.blocked: e['status']='SKIPPED_HOST_BLOCKED';return None
        req=urllib.request.Request(url,headers={'User-Agent':'MIN-Public-Data-Diagnostic/1.0','Accept':'application/json'})
        try:
            with self.opener.open(req,timeout=self.timeout) as r:
                e['http_status']=r.status; e['content_type']=r.headers.get('Content-Type',''); b=r.read(MAX+1)
            if len(b)>MAX: e['status']='TOO_LARGE';return None
            e['bytes']=len(b); e['sha256']=hashlib.sha256(b).hexdigest()
            x=json.loads(b); e['schema']=schema(x); e['status']='JSON_RECEIVED';return x
        except urllib.error.HTTPError as ex:
            e['http_status']=ex.code; e['status']='HTTP_ERROR'
            if ex.code in (401,403,429): self.blocked.add(host)
        except (ValueError,UnicodeError): e['status']='INVALID_JSON_OR_HTML'
        except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.IncompleteRead, http.client.RemoteDisconnected) as ex:
            reason=getattr(ex,'reason',ex)
            e['status']='UNAVAILABLE'; e['error_type']=type(ex).__name__; e['reason_type']=type(reason).__name__
            e['retryable_transport']=isinstance(reason,(TimeoutError,ConnectionError,socket.gaierror,http.client.IncompleteRead,http.client.RemoteDisconnected))
        except Exception as ex: e['status']='UNAVAILABLE';e['error_type']=type(ex).__name__
        return None
