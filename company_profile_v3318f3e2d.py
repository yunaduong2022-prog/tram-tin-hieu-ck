"""Read-only corporate profile, separate from operating research and FA/TA."""
from pathlib import Path
from datetime import date
from html import escape
from urllib.parse import urlsplit
import json, math, re

KEY='company-profile'
LABEL='Hồ sơ DN'

def menu(items):
    items=list(items)
    if KEY in dict(items):return items
    for i,(key,_) in enumerate(items):
        if key=='overview':return items[:i]+[(KEY,LABEL)]+items[i:]
    return items

def safe_url(value):
    try:
        p=urlsplit(str(value or ''));return str(value) if p.scheme in ('http','https') and p.hostname and not p.username and not p.password else ''
    except ValueError:return ''

def text(value):
    return str(value).strip() if isinstance(value,(str,int,float)) and not isinstance(value,bool) and str(value).strip().lower() not in ('','nan','none','null','—','inf','-inf') else ''

def numeric(value,limit=None):
    try:
        if isinstance(value,bool):return None
        n=float(value)
        return n if math.isfinite(n) and n>=0 and (limit is None or n<=limit) else None
    except (TypeError,ValueError,OverflowError):return None

def day(value,asof):
    try:
        d=date.fromisoformat(str(value));return d.isoformat() if d<=asof else ''
    except (ValueError,TypeError):return ''

def load_snapshot(root,code,asof):
    # No cross-symbol fallback. Each section is a dated, independently approved disclosure.
    if not re.fullmatch(r'[A-Z0-9]{1,12}',code):return {}
    p=Path(root)/'company_profile_v3318f3e2d'/f'{code}.json'
    try:
        if not p.is_file() or p.stat().st_size>1_000_000:return {}
        raw=json.loads(p.read_text(encoding='utf-8-sig'))
    except (OSError,ValueError,UnicodeError):return {}
    if not isinstance(raw,dict) or raw.get('symbol')!=code:return {}
    out={}
    for key in ('identity','shareholders','ownership_groups','management','subsidiaries'):
        v=raw.get(key)
        if not isinstance(v,dict) or v.get('verified') is not True:continue
        if not day(v.get('as_of'),asof) or not day(v.get('published'),asof) or v['published']<v['as_of']:continue
        if not text(v.get('source')) or not safe_url(v.get('url')):continue
        out[key]=v
    return out

def shareholder_rows(section,asof):
    rows=section.get('rows',[]); result=[];seen=set()
    if not isinstance(rows,list):return []
    for r in rows:
        if not isinstance(r,dict):continue
        name=text(r.get('name')); stamp=day(r.get('as_of',section.get('as_of')),asof)
        if not name or not stamp or stamp>section['as_of']:continue
        if name.casefold() in seen:return []
        seen.add(name.casefold())
        result.append(dict(name=name,kind=text(r.get('kind')),shares=numeric(r.get('shares')),pct=numeric(r.get('pct'),100),as_of=stamp))
    return result

def ownership_chart(rows,stamp):
    # Only same-date, non-overlapping group/holder snapshots may be graphed.
    if not rows or any(r['as_of']!=stamp or r['pct'] is None for r in rows):return []
    total=sum(r['pct'] for r in rows)
    if total>100.000001:return []
    return [(r['name'],r['pct']) for r in rows]+([('Phần còn lại',100-total)] if total<99.999999 else [])

def group_chart(section,asof):
    vals=section.get('values')
    if not isinstance(vals,dict) or set(vals)!= {'domestic_nonstate','foreign','state'}:return []
    labels={'domestic_nonstate':'Trong nước ngoài Nhà nước','foreign':'Nước ngoài','state':'Nhà nước'}
    numbers=[numeric(vals[k],100) for k in labels]
    if any(v is None for v in numbers) or abs(sum(numbers)-100)>1e-6:return []
    return list(zip(labels.values(),numbers))

def fmt(v,places=2):
    if v is None:return '—'
    return f'{v:,.{places}f}'.replace(',','_').replace('.',',').replace('_','.')

def source(st,s):
    st.caption(f"Nguồn: {s['source']} · Ngày số liệu {s['as_of']} · Công bố {s['published']}")
    st.link_button('Tài liệu gốc',s['url'])

def pie(st,rows,key,dark):
    import plotly.graph_objects as go
    fig=go.Figure(go.Pie(labels=[x[0] for x in rows],values=[x[1] for x in rows],hole=.67,sort=False,textinfo='percent',hovertemplate='%{label}: %{value:.2f}%<extra></extra>'))
    fig.update_layout(height=260,margin=dict(l=8,r=8,t=8,b=8),legend=dict(orientation='h',y=-.08),paper_bgcolor='rgba(0,0,0,0)',font=dict(color='#dce7ee' if dark else '#243544'))
    st.plotly_chart(fig,use_container_width=True,key=key)

def render(st,code,root=None,asof=None,dark=True):
    import research_data_v301 as R
    from stock_navigation_v311 import anchor
    root=R.ROOT if root is None else root;asof=asof or date.today()
    anchor(st,KEY)
    from financial_premium_v3318f1b import head_html
    st.html(head_html('','Hồ sơ doanh nghiệp & cơ cấu cổ đông',dark))
    try:p=R.profile(code,root);info=R.row_for(root,'thong_tin_chung.csv',code)
    except (OSError,ValueError,TypeError,KeyError,UnicodeError):p={};info={}
    snap=load_snapshot(root,code,asof);ident=snap.get('identity',{});fields=ident.get('fields',{})
    if not isinstance(fields,dict):fields={}
    with st.container(border=True):
        st.markdown('**Thông tin doanh nghiệp · '+escape(code)+'**')
        st.dataframe([{'Thông tin':k,'Giá trị':v or '—'} for k,v in [
            ('Tên doanh nghiệp',text(fields.get('legal_name')) or text(p.get('name'))),('Sàn theo hồ sơ lưu trữ',text(p.get('exchange'))),('Ngành theo hồ sơ lưu trữ',text(p.get('sector'))),('Năm thành lập',text(fields.get('founded'))),('Ngày niêm yết',day(fields.get('listed'),asof)),('Trụ sở chính',text(fields.get('headquarters'))),('Vốn điều lệ (tỷ)',text(fields.get('charter_capital_bn')) or text(info.get('Vốn điều lệ (tỷ)'))),('CP lưu hành',text(fields.get('shares_outstanding')) or text(info.get('SLCP lưu hành (cp)'))),('Free-float (%)',text(info.get('%freefloat'))),('Room NN còn lại (%)',text(info.get('%room NN còn lại')))]],hide_index=True,use_container_width=True)
        st.caption('Tên/sàn/ngành và thông tin chứng khoán: hồ sơ MIN lưu trữ; trường không có ngày nguồn không được coi là số hiện hành. Room còn lại không phải tỷ lệ sở hữu nước ngoài.')
        if ident:source(st,ident)
        url=safe_url(fields.get('website')) or safe_url(info.get('Website'))
        if url:st.link_button('Website doanh nghiệp',url)
    l,r=st.columns([1.5,1])
    with l:
        with st.container(border=True):
            st.markdown('**Cổ đông lớn**')
            sh=snap.get('shareholders',{});rows=shareholder_rows(sh,asof) if sh else []
            if rows:
                st.dataframe([{'Cổ đông':x['name'],'Loại':x['kind'] or '—','Số cổ phiếu':fmt(x['shares'],0),'Tỷ lệ (%)':fmt(x['pct']),'Ngày số liệu':x['as_of']} for x in rows],hide_index=True,use_container_width=True);source(st,sh)
            else:st.caption('Chưa có danh sách cổ đông đã đối chiếu nguồn và ngày số liệu.')
    with r:
        with st.container(border=True):
            st.markdown('**Cơ cấu cổ đông**')
            points=ownership_chart(rows,sh['as_of']) if rows and sh.get('non_overlapping') is True else []
            if points:pie(st,points,'min_e2d_holders_'+code,dark)
            else:st.caption('Chưa đủ tỷ lệ cùng ngày, không trùng lặp để vẽ cơ cấu.')
            st.markdown('**Sở hữu theo nhóm**')
            g=snap.get('ownership_groups',{});points=group_chart(g,asof)
            if points:pie(st,points,'min_e2d_groups_'+code,dark);source(st,g)
            else:st.caption('Chưa có cơ cấu trong nước / nước ngoài / Nhà nước cùng ngày đã xác nhận.')
    for key,title,columns in [('management','Ban lãnh đạo & quản trị',{'name':'Họ tên','role':'Chức vụ'}),('subsidiaries','Công ty con & công ty liên kết',{'name':'Tên doanh nghiệp','kind':'Quan hệ','pct':'Tỷ lệ sở hữu (%)'})]:
        with st.container(border=True):
            st.markdown('**'+title+'**');s=snap.get(key,{});rs=s.get('rows',[]);rs=rs if isinstance(rs,list) else []
            table=[{label:(fmt(numeric(x.get(k),100)) if k=='pct' else text(x.get(k)) or '—') for k,label in columns.items()} for x in rs if isinstance(x,dict) and text(x.get('name'))]
            if table:st.dataframe(table,hide_index=True,use_container_width=True);source(st,s)
            else:st.caption('Chưa có dữ liệu đã đối chiếu nguồn và ngày công bố.')
    st.caption('Hồ sơ chỉ đọc; không suy diễn số thiếu, không sử dụng để ghi đè dữ liệu FA, TA hoặc định giá.')
