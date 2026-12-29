"""Read-only HOSE scope. Separate from scanner and backtest; no missing-as-zero."""
from pathlib import Path
import json, math, re
import pandas as pd
import investor_home_v3300 as h

ROOT=Path(__file__).resolve().parent
SOURCE='SSI FastConnect DailyStockPrice'

def num(v):
    try:
        n=float(v)
        return n if not isinstance(v,bool) and math.isfinite(n) else None
    except (TypeError,ValueError):return None

def day(v):return pd.Timestamp(v).normalize().strftime('%Y-%m-%d')

def archive(root,kind,asof):
    try:
        x=json.loads((Path(root)/'data'/'hose_scope_v3309'/kind/(day(asof)+'.json')).read_text(encoding='utf-8'))
        if x['date']==day(asof) and x['market']=='HOSE' and x['schema']==1 and x['source']==('SSI FastConnect Securities' if kind=='catalog' else SOURCE):return x
    except (OSError,ValueError,KeyError,TypeError):pass
    return None

def build(raw,asof,root=ROOT,identity=None,observed_codes=None):
    """Catalog must be same-date and complete to claim total universe. Existing catalog fallback is explicitly partial."""
    asof=pd.Timestamp(asof).normalize(); x=h._clean(raw); x=x[x[h.DAY]<=asof]
    cat=archive(root,'catalog',asof); official=bool(cat and cat.get('complete') is True and isinstance(cat.get('stocks'),dict) and len(cat['stocks'])>=200)
    if official:
        stocks=cat['stocks']; codes=set(stocks)
    else:
        stocks={}
        for r in (identity or {}).values():
            if not isinstance(r,dict):continue
            c=str(r.get('Mã','')).strip().upper(); ex=str(r.get('Sàn','')).strip().upper()
            kind=str(r.get('Loại chứng khoán',r.get('SecType',''))).strip().upper()
            if re.fullmatch(r'[A-Z][A-Z0-9]{2}',c) and ex in ('HOSE','HSX') and kind in ('','ST','S','STOCK','CỔ PHIẾU'):
                stocks[c]={'name':str(r.get('Tên','')),'listed':None};
        codes=set(stocks)
    from hose_public_v3310 import load as public_load, load_catalog, BOARD_SOURCE
    public=public_load(root,'board',day(asof))
    provider_catalog=public or load_catalog(root,day(asof))
    if provider_catalog and not official:
        # Observation-date catalog only; never backdate a current roster.
        stocks=provider_catalog['stocks'];codes=set(stocks)
    # Shared dated evidence supplements partial catalogs, not official membership.
    from listing_transfer_20261228 import CUTOVER, CODES
    if day(asof)>=CUTOVER and not official:
        from security_master import evidence
        known=evidence(Path(root)/'data',day(asof))
        stocks=dict(stocks)
        for c,r in known.items():
            if r.get('exchange')=='HOSE' and r.get('security_type')=='stock':
                stocks.setdefault(c,{'name':'','listed':None})
            elif r.get('exchange')!='HOSE' or r.get('security_type')=='other':
                stocks.pop(c,None)
        # A transferred symbol without valid current evidence cannot be revived by legacy identity.
        for c in CODES:
            if known.get(c,{}).get('exchange')!='HOSE' or known.get(c,{}).get('security_type')!='stock':stocks.pop(c,None)
        codes=set(stocks)
    if observed_codes is not None:
        codes=set(observed_codes); stocks={c:stocks.get(c,{}) for c in codes}; official=False
    filtered=raw[raw[h.CODE].astype(str).str.strip().str.upper().isin(codes|set(h.INDEX)|{'UPCOM'})].copy() if isinstance(raw,pd.DataFrame) and h.CODE in raw else pd.DataFrame(columns=[h.CODE,h.DAY,h.CLOSE,h.VOL])
    ix,_=h.read_index(raw); ix=h._clean(ix); calendar=pd.DatetimeIndex(ix.loc[(ix[h.CODE]=='VNINDEX')&(ix[h.DAY]<=asof),h.DAY].unique()).sort_values()[-252:]
    if len(calendar)==0 or calendar[-1]!=asof:calendar=pd.DatetimeIndex([])
    base=h.calculate(filtered,ix,codes,asof) if len(calendar) else {'coverage':0,'ma':{},'extremes':None,'rows':[]}
    # Reuse adjusted price warehouse until a separate complete SSI history is available.
    # Never stitch adjusted price series from different providers within a metric.
    files=[]; records=[]; current={}
    if official:
        for d in calendar:
            a=archive(root,'daily',d)
            if not a or a.get('complete') is not True or not isinstance(a.get('rows'),dict):continue
            files.append(d)
            for c,r in a['rows'].items():
                if c not in codes:continue
                if d==asof:current[c]=r
                p=num(r.get('adjusted'));v=num(r.get('volume'))
                if p is not None and p>0:records.append({h.CODE:c,h.DAY:d,h.CLOSE:p/1000,h.VOL:v})
    basis='Kho EOD hiện có · lọc HOSE'; metric_raw=filtered
    metric_sources={n:basis for n in (20,50,200,252)}
    if records:
        ssi=pd.DataFrame(records); other=h.calculate(ssi,ix,codes,asof)
        for n in (20,50,200):
            candidate=other['ma'].get(n,(0,0)); old=base['ma'].get(n,(0,0))
            if len(calendar)>=n and set(calendar[-n:]).issubset(files) and candidate[1]>0 and candidate[1]>=old[1]:
                base['ma'][n]=candidate;metric_sources[n]='SSI · giá đóng cửa điều chỉnh'
        if len(files)==252 and other['extremes'] and (not base['extremes'] or other['extremes'][2]>=base['extremes'][2]):
            base['extremes']=other['extremes'];metric_sources[252]='SSI · giá đóng cửa điều chỉnh'
        if len(files)==252:metric_raw=ssi
        if len(set(metric_sources.values()))>1:basis='Nguồn theo từng chỉ tiêu (không ghép chuỗi)'
        elif len(set(metric_sources.values()))==1:basis=metric_sources[20]
    r={z['code']:z for z in base['rows']}
    # Current quotes use exchange reference price when collected; no fake zero for missing.
    quotes={}
    for c in sorted(codes):
        q=current.get(c,{}); price=num(q.get('close'));ref=num(q.get('ref'));hi=num(q.get('ceiling'));lo=num(q.get('floor'))
        if all(v is not None for v in (price,ref,hi,lo)) and 0<lo<=ref<=hi and lo<=price<=hi and hi>lo:
            pct=(price/ref-1)*100;state='ceiling' if price==hi and price>ref else 'floor' if price==lo and price<ref else 'up' if price>ref else 'down' if price<ref else 'flat'
            quotes[c]={'pct':pct,'state':state,'price':price/1000,'source':SOURCE}
        elif public and c in public.get('quotes',{}):
            quotes[c]=public['quotes'][c]
        elif c in r and not (day(asof)==CUTOVER and c in CODES):
            pct=r[c]['change'];quotes[c]={'pct':pct,'state':'up' if pct>0 else 'down' if pct<0 else 'flat','price':r[c]['price'],'source':'EOD · so với đóng cửa trước'}
        else:quotes[c]={'pct':None,'state':'unknown','price':r[c]['price'] if c in r else None,'source':'Chưa đủ dữ liệu tham chiếu'}
    return dict(codes=sorted(codes),catalog_complete=official,stocks=stocks,frame=filtered,metric_raw=metric_raw,stats=base,basis=basis,metric_sources=metric_sources,quotes=quotes,ssi_days=len(files),date=asof,public_catalog=bool(provider_catalog and not official),preview_catalog=observed_codes is not None)

def scope_caption(ctx):
    n=len(ctx['codes']); q=sum(x['pct'] is not None for x in ctx['quotes'].values())
    if ctx.get('preview_catalog'):return f'{n} mã HOSE theo snapshot B32 quan sát; chưa xác minh niêm yết · {q}/{n} mã có biến động giá'
    label=f'{n} cổ phiếu niêm yết HOSE theo danh mục SSI cùng phiên' if ctx['catalog_complete'] else f'{n} mã HOSE theo danh mục iBoard và bằng chứng sàn; chưa xác minh đủ toàn sàn' if ctx.get('public_catalog') else f'{n} mã nhận diện HOSE trong kho hiện có; chưa xác minh đủ danh mục'
    return label+f' · {q}/{n} mã có biến động giá'

def heatmap(st,ctx,groups,caps,dark,open_symbol=None,openable=(),key='hose3309',compact=False):
    import plotly.graph_objects as go
    codes=ctx['codes']; st.caption(scope_caption(ctx))
    if not codes:st.info('Chưa có danh mục HOSE đủ điều kiện. Không thay bằng rổ MIN.');return
    # Every known member gets a tile. No arbitrary cap for missing cap values.
    sizes={c:num(caps.get(c)) for c in codes}; can_cap=all(v is not None and v>0 for v in sizes.values())
    use_cap=can_cap if compact else st.radio('Kích thước ô',['Đều nhau','Vốn hóa'] if can_cap else ['Đều nhau'],horizontal=True,key=key+'_weight')=='Vốn hóa'
    if not can_cap:st.caption('Ô đều nhau để không loại mã thiếu vốn hóa. Không ước tính vốn hóa.')
    sector={}
    for name,members in groups.items():
        if str(name).upper().replace(' ','') in ('VN30','VN100','VNINDEX'):continue
        for c in members:
            if c in codes:sector.setdefault(c,str(name))
    cmap={'up':'#237c53','down':'#a64357','flat':'#a88b36','ceiling':'#8d3ca7','floor':'#138da8','unknown':'#74808b'}
    if not dark:cmap.update(up='#87c4a6',down='#dfa0ae',flat='#dfcc8b',ceiling='#c69cdd',floor='#83d1e3',unknown='#c5cbd0')
    buckets={}; labels=[];parents=[];ids=[];values=[];colors=[];tips=[]
    for c in codes:
        name=sector.get(c,'Chưa phân loại');w=sizes[c] if use_cap else 1; buckets[name]=buckets.get(name,0)+w
        q=ctx['quotes'][c];p=q['pct'];ids.append('c:'+c);parents.append('s:'+name);labels.append(c+('<br>'+f'{p:+.2f}%' if p is not None else '<br>—'));values.append(w);colors.append(cmap[q['state']]);tips.append(f'{c} · {name}<br>'+('Nhóm MIN nghiên cứu: '+ctx['research_children'][c]+'<br>' if c in ctx.get('research_children',{}) else '')+f'{q["source"]}<br>'+('—' if p is None else f'{p:+.2f}%'))
    for name,w in buckets.items():ids.append('s:'+name);parents.append('');labels.append(name);values.append(w);colors.append('#253443' if dark else '#dce7e4');tips.append(name)
    fig=go.Figure(go.Treemap(ids=ids,parents=parents,labels=labels,values=values,branchvalues='total',marker=dict(colors=colors,line=dict(width=1,color='#263440' if dark else '#ffffff')),customdata=tips,hovertemplate='%{customdata}<extra></extra>',textfont=dict(color='white' if dark else '#20332e',size=12),textinfo='label',pathbar=dict(visible=False)))
    fig.update_layout(height=380 if compact else 600,margin=dict(l=0,r=0,t=0,b=0),paper_bgcolor='rgba(0,0,0,0)',uniformtext=dict(minsize=9,mode='hide'))
    st.plotly_chart(fig,use_container_width=True,key=key+'_chart',config={'displayModeBar':False})
    st.caption('Tím: trần · xanh lá: tăng · vàng: không đổi theo nguồn giá · đỏ: giảm · xanh lơ: sàn · xám: thiếu. Trần/sàn chỉ khi có giá giới hạn cùng phiên; giá EOD gốc so với đóng cửa trước, có thể khác tham chiếu ngày điều chỉnh quyền.')
    if not compact and open_symbol:
        opts=sorted(set(codes)&set(openable)); c=st.selectbox('Mã có trang phân tích',opts,index=None,key=key+'_symbol') if opts else None
        st.button('Mở biểu đồ',disabled=not c,key=key+'_open',on_click=lambda:open_symbol(c))
