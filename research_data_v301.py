"""Read-only, per-symbol research adapter. No vendor calls, no global caches."""
from __future__ import annotations
import csv
import json
import math
import re
from datetime import date
from pathlib import Path
from statistics import median
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent / 'data'
MISSING = {'', '-', '—', 'nan', 'none', 'null', 'n/a', 'chưa có'}
EXCLUDED = {'VN30', 'Danh mục cũ của bạn', 'Họ Vingroup', 'Họ Gelex'}
# These are research group distinctions, not changes to the trading universe.
GROUPS = {'VRE': ('BĐS cho thuê bán lẻ', ('VRE',)),
          **{s: ('BĐS khu công nghiệp (tham khảo)', ('KBC','IDC','SZC','BCM')) for s in ('KBC','IDC','SZC','BCM')}}


def clean(v):
    s = str(v).strip() if v is not None else ''
    return '' if s.lower() in MISSING else s


def number(v):
    try:
        n = float(clean(v))
        return n if math.isfinite(n) else None
    except (ValueError, TypeError):
        return None


def symbol(v):
    s = str(v).strip().upper()
    if not re.fullmatch(r'[A-Z0-9]{1,12}', s):
        raise ValueError('Invalid symbol')
    return s


def rows(root, name):
    path = Path(root) / name
    if not path.is_file():
        return
    with path.open(encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)


def row_for(root, name, code, key='Mã'):
    # Duplicate rows with different content must not be silently chosen.
    matches = [r for r in rows(root, name) if clean(r.get(key)).upper() == code]
    return matches[0] if matches and all(r == matches[0] for r in matches) else {}


def facts(row, mapping):
    return {label: n for field, label in mapping.items() if (n := number(row.get(field))) is not None}


BCTC = {'DT thuần TTM (tỷ)': 'Doanh thu thuần TTM (tỷ)',
        'LN sau thuế TTM (tỷ)': 'LNST TTM (tỷ)', 'Tăng trưởng DT thuần (%)': 'Tăng trưởng DT (%)',
        'Tăng trưởng LN sau thuế (%)': 'Tăng trưởng LNST (%)', 'Biên LN ròng TTM (%)': 'Biên LN ròng (%)',
        'ROA TTM (%)': 'ROA TTM (%)', 'ROE TTM (%)': 'ROE TTM (%)'}
BDS = {'DTT TTM (tỷ)': 'Doanh thu thuần TTM (tỷ)', 'LNST hợp nhất TTM (tỷ)': 'LNST hợp nhất TTM (tỷ)',
       'ROE TTM đã xác minh (%)': 'ROE TTM (%)',
       'ROA TTM đã xác minh (%)': 'ROA TTM (%)', 'Biên LNG TTM (%)': 'Biên LN gộp TTM (%)',
       'Nợ vay/VCSH (lần)': 'Nợ vay/VCSH (lần)', 'Tăng trưởng DTT quý YoY (%)': 'Tăng trưởng DT quý YoY (%)',
       'Tăng trưởng LNST công ty mẹ quý YoY (%)': 'Tăng trưởng LNST mẹ quý YoY (%)',
       'Tăng trưởng LNST TTM YoY (%)': 'Tăng trưởng LNST TTM YoY (%)'}
CK = {'Doanh thu hoạt động TTM (tỷ)': 'Doanh thu hoạt động TTM (tỷ)', 'LNST CĐ công ty mẹ TTM (tỷ)': 'LNST mẹ TTM (tỷ)',
      'ROE TTM (%)': 'ROE TTM (%)','ROA TTM (%)': 'ROA TTM (%)','Tăng trưởng doanh thu TTM (%)': 'Tăng trưởng DT TTM (%)',
      'Tăng trưởng LNST TTM (%)': 'Tăng trưởng LNST TTM (%)','Dư nợ margin (tỷ)': 'Dư nợ margin (tỷ)',
      'Margin/VCSH (%)': 'Margin/VCSH (%)','Tỷ lệ vốn khả dụng (%)': 'Tỷ lệ vốn khả dụng (%)'}
BANK = {'ROE': 'ROE (%)','NIM': 'NIM (%)','CASA': 'CASA (%)','NPL': 'NPL (%)','LLR': 'LLR (%)'}
# Avoid undocumented units from specialty inputs. Only display explicitly understood ratios.
RATIOS = {'roe':'ROE (%)','roa':'ROA (%)','margin':'Biên LN gộp (%)','rev_growth':'Tăng trưởng DT (%)',
          'profit_growth':'Tăng trưởng LN (%)','netdebt_ebitda':'Nợ ròng/EBITDA (lần)',
          'interest_cover':'Khả năng trả lãi (lần)','current_ratio':'Thanh toán hiện hành (lần)'}


def financial_blocks(code, root=ROOT):
    code = symbol(code)
    out = []
    def append(name, row, mapping, period, source, updated='', caution=''):
        values = facts(row, mapping)
        if values:
            out.append(dict(file=name, period=clean(period), source=clean(source), updated=clean(updated), values=values, caution=caution))
    r = row_for(root, 'bctc.csv', code)
    append('bctc.csv', r, BCTC, r.get('Kỳ BCTC'), '', caution='Bảng tổng hợp nội bộ; chưa xác minh BCTC gốc trong module này.')
    r = row_for(root, 'bds_fa_inputs.csv', code)
    append('bds_fa_inputs.csv',r,BDS,r.get('Kỳ nguồn'),r.get('Nguồn TTM bổ sung') or r.get('Nguồn'),r.get('Ngày cập nhật nguồn'),
           'Nguồn tổng hợp FA hiện có; không trộn kỳ và không coi dữ liệu này là BCTC đã kiểm toán. '+clean(r.get('Ghi chú kiểm tra')))
    r = row_for(root, 'ck_fa_inputs.csv', code)
    append('ck_fa_inputs.csv',r,CK,r.get('Kỳ BCTC'),r.get('Nguồn'),r.get('Ngày công bố nguồn'))
    r = row_for(root, 'bank_fa_inputs.csv', code, 'symbol')
    append('bank_fa_inputs.csv',r,BANK,r.get('period_end'),r.get('source'),r.get('published_date'), 'Theo bảng đầu vào FA ngân hàng.')
    for name in ('retail_fa_inputs.csv','steel_fa_inputs.csv','oil_fa_inputs.csv','port_fa_inputs.csv','shipping_fa_inputs.csv'):
        r = row_for(root,name,code,'code')
        mapping=dict(RATIOS)
        if name in ('port_fa_inputs.csv','shipping_fa_inputs.csv'):
            mapping['margin']='Biên EBITDA hoạt động (%)'
        append(name,r,mapping,r.get('period'),'Bảng đầu vào FA chuyên ngành hiện có',r.get('pub'),
               'Chỉ tiêu theo định nghĩa của module FA nguồn; kỳ không rõ được ghi là chưa xác định.')
    return out


def profile(code, root=ROOT):
    code = symbol(code)
    r = row_for(root,'company_directory.csv',code,'symbol')
    b = row_for(root,'bctc.csv',code)
    f = row_for(root,'fundamentals.csv',code)
    return {'code': code,'name': clean(r.get('company_name')) or clean(f.get('Tên công ty')) or code,
            'sector': clean(b.get('Ngành')), 'exchange': clean(b.get('Sàn')),
            'valuation_date': clean(f.get('Cập nhật')),'valuation': facts(f, {'P/E':'P/E','P/B':'P/B','ROE':'ROE (%)','P/E TB 3N':'P/E TB 3 năm','P/B TB 3N':'P/B TB 3 năm'})}


def quarterly_growth(code, root=ROOT):
    code = symbol(code)
    r = row_for(root,'lnst_quy.csv',code)
    if clean(r.get('Tổng hợp')) != '0':
        return []
    found = []
    for k,v in r.items():
        m = re.fullmatch(r'Q([1-4])/(\d{2})',k or '')
        if m:
            q,y = int(m[1]),int(m[2]); found.append((y,q,k,number(v)))
    return [{'period':k,'growth':n} for _,_,k,n in sorted(found)] if any(x[3] is not None for x in found) else []


def history(code, root=ROOT):
    code = symbol(code)
    out = {}
    for r in rows(root,'fundamentals_history.csv'):
        if clean(r.get('Mã')).upper()!=code: continue
        stamp=clean(r.get('Ngày chụp'))
        try: date.fromisoformat(stamp)
        except ValueError: continue
        vals = facts(r, {'P/E':'P/E','P/B':'P/B','ROE':'ROE (%)','Điểm FA':'Điểm FA'})
        if stamp in out and out[stamp]!=vals:
            out[stamp] = {} # conflicting snapshot: no usable numbers
        else: out[stamp]=vals
    return [dict(date=k,**v) for k,v in sorted(out.items()) if v]


def peer_group(code, groups):
    code = symbol(code)
    if code in GROUPS: return GROUPS[code]
    for name,codes in groups.items():
        if name not in EXCLUDED and code in codes:
            return name+' (rổ ngành tham khảo)', tuple(codes)
    return 'Chưa phân nhóm', (code,)


def peers(code, groups, root=ROOT):
    label, universe = peer_group(code,groups)
    h=history(code,root)
    if not h or len(universe)<2: return label, '', []
    stamp=h[-1]['date']; wanted=set(universe)
    found={}
    for r in rows(root,'fundamentals_history.csv'):
        c=clean(r.get('Mã')).upper()
        if c not in wanted or clean(r.get('Ngày chụp'))!=stamp: continue
        vals=facts(r,{'P/E':'P/E','P/B':'P/B','ROE':'ROE (%)','Điểm FA':'Điểm FA'})
        if c in found and vals != found[c]: found[c]={}
        else: found[c]=vals
    return label,stamp,[{'Mã':c,**v} for c,v in sorted(found.items(),key=lambda item:(item[0]!=code,item[0])) if v]


def drivers(code, groups, root=ROOT):
    code=symbol(code)
    label, _ = peer_group(code,groups)
    # Do not transfer housing-sector thesis onto VRE or industrial parks.
    scopes={code}
    if code not in GROUPS:
        scopes.update(n for n,cs in groups.items() if n not in EXCLUDED and code in cs)
    return [{k:clean(v) for k,v in r.items() if k} for r in rows(root,'dong_luc_nganh.csv') if clean(r.get('Phạm vi')) in scopes and clean(r.get('Nội dung'))]


def source_url(v):
    s=clean(v)
    try:
        p=urlsplit(s)
        return s if p.scheme=='https' and p.hostname and not p.username and not p.password else ''
    except ValueError: return ''


def research_notes(code, root=ROOT, asof=None):
    """Optional manually reviewed structured evidence; missing is explicit, no invented content."""
    code=symbol(code); asof=asof or date.today()
    path=Path(root)/'stock_research'/f'{code}.json'
    empty={'profile':[], 'thesis':[], 'risks':[], 'catalysts':[], 'targets':[]}
    if not path.is_file(): return empty
    if path.stat().st_size>256_000: raise ValueError('Research file exceeds 256 KB')
    raw=json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(raw,dict) or raw.get('symbol')!=code: raise ValueError('Research symbol mismatch')
    for k in empty:
        items=raw.get(k,[])
        if not isinstance(items,list): raise ValueError('Research section must be list')
        for item in items:
            if not isinstance(item,dict): continue
            url=source_url(item.get('url')); src=clean(item.get('source')); stamp=clean(item.get('date'))
            try: published=date.fromisoformat(stamp)
            except ValueError: continue
            if not url or not src or published>asof or item.get('reviewed') is not True: continue
            if k=='targets':
                target=number(item.get('target_vnd')); broker=clean(item.get('broker')); rec=clean(item.get('rating'))
                if not broker or target is None or target<=0: continue
                empty[k].append(dict(broker=broker,target_vnd=target,rating=rec,date=stamp,source=src,url=url,method=clean(item.get('method')),horizon=clean(item.get('horizon'))))
            elif clean(item.get('text')):
                empty[k].append(dict(text=clean(item['text']),date=stamp,source=src,url=url))
    return empty


def consensus(targets, price_vnd=None, asof=None, max_age=180):
    asof=asof or date.today(); by={}; conflicts=set()
    for t in targets:
        stamp=date.fromisoformat(t['date']); age=(asof-stamp).days
        if age<0 or age>max_age: continue
        k=' '.join(t['broker'].casefold().split()); old=by.get(k)
        if old is None or t['date']>old['date']: by[k]=t; conflicts.discard(k)
        elif t['date']==old['date'] and t['target_vnd']!=old['target_vnd']: conflicts.add(k)
    selected=sorted((v for k,v in by.items() if k not in conflicts),key=lambda v:v['broker'].casefold())
    values=[t['target_vnd'] for t in selected]; med=median(values) if values else None
    px=number(price_vnd)
    return {'rows':selected,'median':med,'min':min(values) if values else None,'max':max(values) if values else None,
            'upside':(med/px-1)*100 if med is not None and px is not None and px>0 else None}


def archived_note(code,root=ROOT):
    p=Path(root)/'nhan_dinh_ma'/f'{symbol(code)}.md'
    if p.is_file() and p.stat().st_size<=128_000: return p.read_text(encoding='utf-8-sig')
    return ''
