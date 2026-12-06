"""Session-local named screener presets and portable JSON; no shared server files."""
import json
import math

RESULT_DEFAULTS = {"kq_search": "", "kq_term": "Tất cả", "kq_sort": "Mã A → Z"}
NUM_LIMITS = {"fp_score": (0,10), "fp_rs": (.8,1.5), "fp_vol": (0,5), "fp_fa_min": (0,100)}

def validate(values, defaults, choices):
    defaults = {**defaults, **RESULT_DEFAULTS}
    # Accept complete older schemas only; newer conditions default to disabled.
    breakout = {"fp_break_high", "fp_break_low"}
    streak = {k for k in defaults if k.startswith("fp_streak_")}
    reverse = {k for k in defaults if k.startswith("fp_reverse_")}
    if isinstance(values, dict):
        missing = set(defaults) - set(values)
        # Complete legacy schemas, including UI 2.3.
        if missing in (breakout, streak, breakout | streak, reverse, reverse | breakout, reverse | streak, reverse | breakout | streak) and set(values) <= set(defaults):
            values = {**values, **{k: defaults[k] for k in missing}}
    if not isinstance(values, dict) or set(values) != set(defaults):
        raise ValueError('Cấu hình không đúng phiên bản bộ lọc.')
    out = {}
    for k, d in defaults.items():
        v = values[k]
        if isinstance(d, bool):
            if type(v) is not bool: raise ValueError(k)
        elif isinstance(d, list):
            if not isinstance(v,list) or len(v)>200 or any(not isinstance(x,str) or x not in choices.get(k,[]) for x in v): raise ValueError(k)
            v = list(dict.fromkeys(v))
        elif isinstance(d, (int,float)):
            if type(v) not in (int,float) or not math.isfinite(v): raise ValueError(k)
            lo,hi = (1,10000) if k.startswith("fp_reverse_") else (0,10000) if k.startswith("fp_streak_") else NUM_LIMITS.get(k,(0,1e12))
            if not lo <= v <= hi or (type(d) is int and v != int(v)): raise ValueError(k)
            v = type(d)(v)
        elif isinstance(d,str):
            if not isinstance(v,str) or len(v)>300 or (k in choices and v not in choices[k]): raise ValueError(k)
        else: raise ValueError(k)
        out[k]=v
    if out['fp_cap_mode']=='Khoảng tùy chỉnh' and out['fp_cap_max']>0 and out['fp_cap_min']>out['fp_cap_max']:
        raise ValueError('Khoảng vốn hóa không hợp lệ.')
    for group in ("streak", "reverse"):
        for side in ("up", "down"):
            prefix = f"fp_{group}_{side}_"
            if out.get(prefix+"mode") == "Khoảng" and out[prefix+"n"] > out[prefix+"end"]:
                raise ValueError("Khoảng số phiên không hợp lệ.")
    return out

def snapshot(state, defaults, choices):
    values = {k:state.get(k,d) for k,d in {**defaults,**RESULT_DEFAULTS}.items()}
    for k,d in RESULT_DEFAULTS.items():
        if values[k] is None: values[k]=d
    return validate(values,defaults,choices)

def name_checked(name):
    if not isinstance(name,str) or not 1<=len(name.strip())<=80 or any(ord(c)<32 for c in name): raise ValueError('Tên bộ lọc phải từ 1–80 ký tự.')
    return name.strip()

def encode(name, values):
    return json.dumps({'version':1,'name':name_checked(name),'filters':values},ensure_ascii=False,allow_nan=False,indent=2).encode('utf-8')

def decode(raw, defaults, choices):
    if len(raw)>65536: raise ValueError('File cấu hình quá lớn.')
    doc=json.loads(raw.decode('utf-8-sig'))
    if not isinstance(doc,dict) or set(doc)!={'version','name','filters'} or type(doc['version']) is not int or doc['version']!=1: raise ValueError('File không đúng định dạng MIN Trading.')
    return name_checked(doc['name']),validate(doc['filters'],defaults,choices)

def apply(state, values):
    for k,v in values.items(): state[k]=list(v) if isinstance(v,list) else v
    state['kq_page']=1

def status_short(value):
    if not isinstance(value,str): return value
    return (value.replace('Tham khảo · BANK FA ước tính','Tham khảo · Bank ước tính')
                 .replace('Tham khảo · độ phủ','Tham khảo · độ phủ')
                 .replace('Đủ dữ liệu · BANK FA','Đủ · Bank FA')
                 .replace('Đủ điểm theo ngành · EOD ước tính','Đủ ngành · EOD ước tính')
                 .replace('Đủ chỉ tiêu FA','Đủ chỉ tiêu')
                 .replace('Thiếu P/B · chỉ có /85','Thiếu P/B · /85'))
