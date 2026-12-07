"""Fail-closed staged update. Never overwrites the working repository."""
from pathlib import Path
import ast, hashlib, json, re, sys

HERE = Path(__file__).resolve().parent
ANCHORS = json.loads((HERE/'anchors.json').read_text(encoding='utf8'))
OLD_HM = 'advanced_heatmap_ui2810.py'
NEW_HM = 'advanced_heatmap_ui2811.py'
HELPER = 'min_memory_ui2811.py'
MARK = '# MIN_UI2811_MEMORY_V1'
CAPS = {
 'app.py': {'load_raw':1,'load_eod':1,'build_frames':1,'load_vnstock_history':1,'load_vnstock_quotes':2,'load_vn30':1,'screener_cached':1,'_wb_meta_maps_cached':2,'_t2_opportunities_cached':2,'waiting_cached':2,'_native_hourly_symbol_cached':8,'_dnse_chart_cached':16},
 'nhom_nganh_data.py': {'pivots':1},
 'market_view.py': {'_load_eod':1,'_daily':2,'_ff_csv':2},
 'sector_ranking.py': {'_sector_metrics':2,'load_snapshots':2},
 'market_overview.py': {'_sector_cached':2},
 'vnindex_view.py': {'_panel':2,'_auto_view':8},
 'min_t2_swing.py': {'_cached_scan_t2_ma20volume_v4':2},
}
MODIFIED=tuple(CAPS)+('startup_accel.py',)
NEW=(HELPER,NEW_HM)

def norm(b):return b.decode('utf-8-sig').replace('\r\n','\n')
def digest(s):return hashlib.sha256(s.encode('utf8')).hexdigest()
def once(s,a,b):
    if s.count(a)!=1:raise ValueError('Anchor mismatch: '+a[:110])
    return s.replace(a,b,1)
def fn(s,name):
    nodes=[n for n in ast.walk(ast.parse(s)) if isinstance(n,ast.FunctionDef) and n.name==name]
    if len(nodes)!=1:raise ValueError('Expected exactly one function '+name)
    return nodes[0]
def fn_text(s,n):return ''.join(s.splitlines(keepends=True)[n.lineno-1:n.end_lineno])

def cap_decorator(s,file,name,cap):
    n=fn(s,name); ds=n.decorator_list
    if len(ds)!=1:raise ValueError('Unexpected cache decorator count: '+file+':'+name)
    d=ds[0]
    if not isinstance(d,ast.Call) or ast.unparse(d.func) not in ('st.cache_data','st.cache_resource'):
        raise ValueError('Not a known Streamlit cache: '+name)
    old=ANCHORS[file][name]['decorator']
    if ast.unparse(d)!=old:raise ValueError('Cache decorator changed: '+file+':'+name)
    if any(k.arg is None for k in d.keywords):raise ValueError('Unexpected cache kwargs')
    lines=s.splitlines(keepends=True)
    if d.lineno!=d.end_lineno:raise ValueError('Multiline cache decorator: '+name)
    i=d.lineno-1; line=lines[i]
    # Preserve all other arguments, comments and indentation.
    if re.search(r'\bmax_entries\s*=\s*\d+',line):
        lines[i]=re.sub(r'\bmax_entries\s*=\s*\d+',f'max_entries={cap}',line,count=1)
    else:
        pos=d.end_col_offset # AST is UTF-8 byte offset; use raw bytes to locate ')'.
        b=line.encode('utf8'); assert b[pos-1:pos]==b')'
        lines[i]=(b[:pos-1]+f', max_entries={cap}'.encode()+b[pos-1:]).decode('utf8')
    return ''.join(lines)

def patch_app(s, require_ui=True):
    if MARK in s:raise ValueError('Already patched or partial patch; inspect before proceeding.')
    if require_ui:
        if '# MIN_GLOBAL_UI_2810: screener presentation' not in s:raise ValueError('Can UI 2.8.10.1 truoc.')
        for name in ('_fp288_view','_fp26_extra_view'):
            n=fn(s,name)
            if not any(isinstance(x,ast.Import) and any(a.name=='advanced_heatmap_ui2810' and a.asname=='HM' for a in x.names) for x in ast.walk(n)):
                raise ValueError('UI 2.8.10.1 import mismatch: '+name)
        s=once(s,'import advanced_heatmap_ui2810 as HM\n    if mode == "Cơ bản":','import advanced_heatmap_ui2811 as HM\n    if mode == "Cơ bản":')
        if s.count('import advanced_heatmap_ui2810 as HM')!=1:raise ValueError('Unexpected heatmap imports')
        s=s.replace('import advanced_heatmap_ui2810 as HM','import advanced_heatmap_ui2811 as HM')
    for name in ('build_frames','drop_small_caps','load_eod'):
        if digest(fn_text(s,fn(s,name)))!=ANCHORS['app.py'][name]['body']:
            raise ValueError('Core function changed: '+name)
    old=fn_text(s,fn(s,'build_frames'))
    new='''def build_frames(raw: pd.DataFrame, ver: str = "") -> dict:
    # Same engine and retention; avoid duplicating the full daily frame.
    from min_memory_ui2811 import build_frames_low_memory
    return build_frames_low_memory(raw, E, _slim_f32, DAILY_KEEP, W_KEEP)
'''
    s=once(s,old,new)
    s=once(s,'last = raw.sort_values("Ngày").groupby("Mã")["Giá đóng cửa"].last()',
        'last = raw[["Ngày", "Mã", "Giá đóng cửa"]].sort_values("Ngày").groupby("Mã")["Giá đóng cửa"].last()')
    s=once(s,'_cache_last_bars = (df.sort_values(["Mã", "Ngày"])\n                    .drop_duplicates(subset=["Mã"], keep="last")[_cache_cols])',
        '_cache_last_bars = (df[_cache_cols].sort_values(["Mã", "Ngày"])\n                    .drop_duplicates(subset=["Mã"], keep="last"))')
    # Load prepared EOD only for EOD mode; Excel sessions do not deserialize it.
    s=once(s,'_PREPARED = SC.load_if_valid() if HAS_EOD else None','_PREPARED = None')
    s=once(s,'if data_mode == MODE_EOD:\n    if not HAS_EOD:',
        'if data_mode == MODE_EOD:\n    _PREPARED = SC.load_if_valid() if HAS_EOD else None\n    if not HAS_EOD:')
    # EOD loader already calls E.clean_raw. Keep Excel/live path exactly as before.
    s=once(s,'raw = drop_small_caps(E.clean_raw(raw))',
        'raw = drop_small_caps(raw if data_mode == MODE_EOD else E.clean_raw(raw))')
    # Only clear EOD load cache after the verified bundle has been saved.
    s=once(s,'"market":(mkt,mkt_src), "screener":res_df.copy()})',
        '"market":(mkt,mkt_src), "screener":res_df.copy()})\n        load_eod.clear()  # prepared bundle owns raw; no redundant serialized EOD cache')
    s=once(s,'# MIN_FUND_RESEARCH_EXCLUDE_20261124',
        MARK+'\nfrom min_memory_ui2811 import rss_mb as _min_rss_mb, memory_event as _min_memory_event\n'
        'if data_mode == MODE_EOD and _PREPARED is None:\n    _min_memory_event("STARTUP_READY")\n'
        '_min_rss = _min_rss_mb()\nif _min_rss is not None:\n    st.sidebar.caption(f"UI 2.8.11 · RAM sau khởi tạo: {_min_rss:.0f} MiB")\n'
        '# MIN_FUND_RESEARCH_EXCLUDE_20261124')
    return s

def patch_startup(s):
    return once(s,"'cap_filter.py', 'fund_guard.py', 'watchlist.py', 'startup_accel.py',",
        "'cap_filter.py', 'fund_guard.py', 'watchlist.py', 'startup_accel.py', 'min_memory_ui2811.py',")

def patch_heatmap(s):
    expected='0f9ab43cb33af664ff5df75d598202d84957fcde4f569c4e115949c8b2a4487a'
    if digest(s)!=expected:raise ValueError('Heatmap source differs from exact UI 2.8.10.1. Refusing overwrite.')
    return once(s,"if label=='Đủ chỉ tiêu':full+=1", "if ' '.join(label.casefold().split()) in ('đủ chỉ tiêu','đủ chỉ tiêu fa'):full+=1")

def stage(repo,dest):
    raws={f:(repo/f).read_bytes() for f in MODIFIED+(OLD_HM,)}
    if MARK in norm(raws['app.py']):raise ValueError('UI 2.8.11 already present or partial; no changes.')
    for f in NEW:
        if (repo/f).exists():raise ValueError('New module already exists: '+f)
    out={f:norm(raws[f]) for f in MODIFIED}
    out['app.py']=patch_app(out['app.py'])
    for f, caps in CAPS.items():
        for name,cap in caps.items():out[f]=cap_decorator(out[f],f,name,cap)
    out['startup_accel.py']=patch_startup(out['startup_accel.py'])
    out[NEW_HM]=patch_heatmap(norm(raws[OLD_HM]))
    out[HELPER]=(HERE/HELPER).read_text(encoding='utf8')
    for f,s in out.items():compile(s,f,'exec')
    for sub in ('before','after'):(dest/sub).mkdir(parents=True,exist_ok=True)
    for f,b in raws.items():(dest/'before'/f).write_bytes(b)
    for f,s in out.items():
        b=raws.get(f,b'')
        if b'\r\n' in b and b'\n' not in b.replace(b'\r\n',b''):s=s.replace('\n','\r\n')
        (dest/'after'/f).write_bytes(s.encode('utf-8-sig' if b.startswith(b'\xef\xbb\xbf') else 'utf8'))
    (dest/'changed.txt').write_text('\n'.join(out)+'\n',encoding='ascii')
    return 'READY'

if __name__=='__main__':
    try:print(stage(Path(sys.argv[1]),Path(sys.argv[2])))
    except Exception as exc:print(str(exc),file=sys.stderr);sys.exit(1)
