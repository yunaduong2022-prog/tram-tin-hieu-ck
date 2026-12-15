"""User-local URL bookmarks, guarded presets and metadata audit. No server-side preferences."""
import json
import math
import re
import csv
import io

PARAM = 'min3155_filter'
CODE_PARAM = 'min3155_code'
SORT_KEYS = ('min3152_sort_strength','min3152_sort_toHi','min3152_sort_x20')
DEFAULTS = {'min315_industry':'Tất cả','min315_exchange':'Tất cả','min315_scope':'Toàn bộ mã',
            'min3153_liq':0,'min3154_cap_mode':0,'min3154_cap_min':0.0,'min3154_cap_max':0.0,
            'min315_stats_view':'Biến động giá','min3152_sort_strength':'strength',
            'min3152_sort_toHi':'toHi','min3152_sort_x20':'x20','min3155_exclude_snapshot':False}
PRESETS = {'Toàn bộ rổ nghiên cứu':(0,0,'strength'), 'Cổ phiếu dẫn dắt':(5000,20,'strength'),
           'Trading ngắn hạn':(2000,10,'breakout'), 'Xu hướng trung hạn':(5000,20,'leader'),
           'Bluechip thanh khoản cao':(10000,50,'strength')}
SORTS = {'strength','breakout','leader','toHi','x20','cap_high','cap_low'}


def normalized(values):
    out = dict(DEFAULTS)
    if not isinstance(values, dict): return out
    for k in ('min315_industry','min315_exchange'):
        v=values.get(k)
        if isinstance(v,str) and 0<len(v)<=160 and not any(ord(c)<32 for c in v):out[k]=v
    for k, choices in {'min315_scope':('Toàn bộ mã','Watchlist'),'min3153_liq':(0,1,5,10,20,50),
                       'min3154_cap_mode':(0,500,1000,2000,5000,10000,50000,'custom'),
                       'min315_stats_view':('Biến động giá','Phạm vi giá','Thanh khoản')}.items():
        v=values.get(k)
        if not isinstance(v,bool) and isinstance(v,(str,int)) and v in choices:out[k]=v
    for k in ('min3154_cap_min','min3154_cap_max'):
        v=values.get(k)
        if type(v) in (int,float) and 0<=v<=1e10 and math.isfinite(v):out[k]=float(v)
    for k in SORT_KEYS:
        v=values.get(k)
        if isinstance(v,str) and v in SORTS:out[k]=v
    if type(values.get('min3155_exclude_snapshot')) is bool:out['min3155_exclude_snapshot']=values['min3155_exclude_snapshot']
    return out


def preset(name):
    cap,liq,metric=PRESETS[name]
    return dict(DEFAULTS,min3154_cap_mode=cap,min3153_liq=liq,min3152_sort_strength=metric)


def encode(state):
    return json.dumps(normalized({k:state.get(k) for k in DEFAULTS}),ensure_ascii=False,separators=(',',':'))


def decode(token):
    if not isinstance(token,str) or not token or len(token)>3000:return None
    try:
        obj=json.loads(token)
        return normalized(obj) if isinstance(obj,dict) else None
    except (ValueError,TypeError,RecursionError):return None


def restore_once(state, token):
    if not token or state.get('_min3155_restored')==token:return False
    values=decode(token)
    if values is None:return False
    state.update(values);state['_min3155_restored']=token
    return True


def route_query(state, params, codes):
    """Before NAV widgets: validate ticker, consume one-shot link, restore bookmarked filters."""
    restored=restore_once(state,params.get(PARAM))
    raw=params.get(CODE_PARAM)
    if raw:
        del params[CODE_PARAM]
        c=str(raw).strip().upper()
        if re.fullmatch(r'[A-Z0-9]{3}',c) and c in codes:
            state['selected_code']=c
            state['_nav_pending']=('Cổ phiếu','Biểu đồ')
            return
    if restored:state['_nav_pending']=('Cổ phiếu','Thống kê giao dịch')


def filter_snapshot(rows, exclude):
    return [r for r in rows if not exclude or r.get('Loại vốn hóa')!='snapshot']


def audit_csv(rows):
    """Complete research universe, including missing values, for offline source review."""
    keys=['Mã','Tên doanh nghiệp','Ngành','Sàn','Ngày nguồn sàn','Nguồn sàn','Vốn hóa (tỷ)',
          'Loại vốn hóa','Nguồn vốn hóa','Ngày nguồn vốn hóa','Ngày giá vốn hóa','SLCP tham chiếu','Cần rà soát']
    out=io.StringIO();writer=csv.DictWriter(out,fieldnames=keys,extrasaction='ignore');writer.writeheader()
    def safe(v):
        # Excel formula injection guard; retain numeric values as numbers.
        if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@','\t','\r','\n')):return "'"+v
        return v
    for row in rows:
        flags=[]
        if row.get('Ngành') in (None,'','Chưa phân loại'):flags.append('Thiếu ngành')
        if row.get('Sàn') in (None,'','Chưa phân loại'):flags.append('Thiếu sàn')
        elif 'HISTORICAL' in str(row.get('Nguồn sàn')):flags.append('Sàn lịch sử')
        if row.get('Vốn hóa (tỷ)') is None:flags.append('Thiếu vốn hóa')
        elif row.get('Loại vốn hóa')=='snapshot':flags.append('Vốn hóa snapshot')
        elif not row.get('Ngày nguồn vốn hóa'):flags.append('SLCP chưa có ngày nguồn')
        writer.writerow({k:safe(v) for k,v in dict(row,**{'Cần rà soát':'; '.join(flags)}).items()})
    return out.getvalue().encode('utf-8-sig')
