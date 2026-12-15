"""Flow bookmarks use a separate bounded token, reuse common statistics filters."""
import json
from stock_presets_v3155 import normalized, PARAM as STATS_PARAM, CODE_PARAM
PARAM='min3160_flow'
OPTIONS={'min3160_view':('Xếp hạng dòng tiền','Chi tiết cổ phiếu'),
         'min3160_source':('Khối ngoại','Tự doanh','Cả hai'),
         'min3160_period':(20,1,5,10),'min3160_sort':('buy','sell','days','ratio'),
         'min3160_rank_source':('foreign','proprietary'),
         'min3160_preset':('Tùy chỉnh','Toàn bộ rổ nghiên cứu','Cổ phiếu dẫn dắt','Trading ngắn hạn','Xu hướng trung hạn','Bluechip thanh khoản cao')}


def preserve(state):
    for k in (*OPTIONS,'min3160_anchor','min3160_code'):
        if k in state:state[k]=state[k]


def encode(state):
    value=normalized(dict(state))
    for k,choices in OPTIONS.items():
        v=state.get(k);value[k]=v if type(v) in (str,int) and v in choices else choices[0]
    # Bookmark follows latest EOD, deliberately not a stale historical anchor.
    return json.dumps(value,ensure_ascii=False,separators=(',',':'))


def restore(state,params):
    token=params.get(PARAM)
    if not isinstance(token,str) or len(token)>3000 or state.get('_min3160_restored')==token or params.get(CODE_PARAM):return False
    try:
        obj=json.loads(token)
        if not isinstance(obj,dict):return False
        state.update(normalized(obj))
        for k,choices in OPTIONS.items():
            v=obj.get(k);state[k]=v if type(v) in (str,int) and v in choices else choices[0]
        state['min3160_anchor']='latest'
        state['_min3160_restored']=token;state['_nav_pending']=('Cổ phiếu','Dòng tiền')
        return True
    except (TypeError,ValueError,RecursionError):return False
