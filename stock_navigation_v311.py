"""V3.1.1 display-only views. No new FA, TA, execution or backtest rules."""
from html import escape
from stock_foundation_v310 import number,fmt_vn

STANDARD=('Dual Ichimoku','Giá MA (D/W/M)','Khối lượng','RS vs VNINDEX','RSI')
COMPACT=('Dual Ichimoku','Khối lượng')

def presets(options):
    return {'Gọn':list(COMPACT),'Chuẩn':list(STANDARD),'Đầy đủ':list(options)}

def frame_direction(frames,key):
    f=frames.get(key) or {}
    d=number(f.get('dir'))
    return int(d) if f.get('enough') and d in (-1,0,1) else None

def plan_status(plan):
    """Reuse existing setup state; do not activate solely from forecast or MTF score."""
    p=plan or {}; s=p.get('state'); entry=number(p.get('entry')); stop=number(p.get('stop')); close=number(p.get('close'))
    if p.get('broken'):return 'invalid'
    if s=='WEAK':return 'weak'
    if s=='WATCH' or p.get('below_entry'):return 'watch'
    if s not in ('BOTTOM','BASE_HL','BREAKOUT','TREND'):return 'none'
    if None in (entry,stop,close) or not 0<stop<entry or close<entry:return 'none'
    if s=='BREAKOUT' and not (close>max(number(p.get('tenkan')) or float('inf'),number(p.get('kijun')) or float('inf'))):return 'watch'
    if s!='TREND' and (close/entry-1)>0.05:return 'extended'
    # Existing historical setup, not a new current-session order.
    return 'active'

def horizon_views(frames,ma_states,plan=None,*,fresh=True,fa=None,valuation=None,price_ctx=None):
    """Directional interpretation only. Long-term investment requires independent FA/valuation/thesis."""
    d,w,m=(frame_direction(frames,t) if fresh else None for t in ('D','W','M'))
    status=plan_status(plan) if fresh else 'none'
    if d is None: short=('CHƯA ĐỦ DỮ LIỆU','gray','Chưa đủ dữ liệu Ngày cập nhật.')
    elif status in ('invalid','weak'):short=('HẠN CHẾ TRADING','red','Cấu trúc giao dịch yếu hoặc kế hoạch đã mất hiệu lực.')
    elif d>0 and status=='active':short=('CÓ THỂ TRADING','green','Khung Ngày nghiêng tăng; không đồng nghĩa mua ngay.')
    elif d>0:short=('CÓ THỂ TRADING','green','Khung Ngày nghiêng tăng; '+('giá đã chạy xa, không đuổi.' if status=='extended' else 'theo dõi diễn biến tại hỗ trợ và kháng cự.'))
    elif d<0:short=('HẠN CHẾ TRADING','red','Khung Ngày nghiêng giảm; ưu tiên theo dõi rủi ro.')
    else:short=('CHỜ TÍN HIỆU','amber','Khung Ngày đi ngang; chưa có hướng rõ.')
    if fresh and price_ctx and d is not None:
        from stock_trading_context_v3111 import short_note, caution_at_resistance
        location=price_ctx.get('status')
        if location=='breakdown':short=('HẠN CHẾ TRADING','red',short_note(price_ctx))
        elif short[0]=='CÓ THỂ TRADING':
            short=(short[0],'amber' if (location in ('near_resistance','extended','above_unconfirmed') or caution_at_resistance(price_ctx)) else short[1],short_note(price_ctx))
        elif short_note(price_ctx):short=(short[0],short[1],short[2]+' '+short_note(price_ctx))
    if w is None:mid=('CHƯA ĐỦ DỮ LIỆU','gray','Chưa đủ dữ liệu Tuần.')
    elif w<0:mid=('CHƯA TÍCH CỰC','red','Xu hướng Tuần nghiêng giảm.')
    elif w==0:mid=('CHỜ XÁC NHẬN','amber','Xu hướng Tuần chưa rõ; theo dõi cấu trúc giá.')
    elif ma_states.get('Trung hạn')=='GIẢM':mid=('ĐANG CẢI THIỆN','amber','Tuần nghiêng tăng nhưng cấu trúc MA trung hạn còn giảm.')
    else:mid=('TÍCH CỰC','green','Xu hướng Tuần nghiêng tăng.')
    ma=ma_states.get('Dài hạn')
    if m is None:long=('CHƯA ĐỦ DỮ LIỆU','gray','Chưa đủ dữ liệu Tháng.')
    elif m<0 or ma=='GIẢM':long=('CHƯA TÍCH CỰC','red','Xu hướng Tháng hoặc cấu trúc MA dài hạn còn giảm.')
    elif m>0:long=('TÍCH CỰC VỀ KỸ THUẬT','green','Khung Tháng nghiêng tăng; cần đánh giá thêm nền tảng cơ bản.')
    else:long=('TRUNG TÍNH','amber','Khung Tháng chưa có xu hướng rõ ràng.')
    # Existing metrics provide context, not a new composite grade or an invented thesis.
    v=valuation or {}; fields=[f'{k}: {v[k]}' for k in ('P/E','P/B') if v.get(k) not in (None,'','—')]
    score=fa if isinstance(fa,dict) else {}
    f=number(score.get('fa')); scale=number(score.get('fa_scale',100))
    context=('FA '+fmt_vn(f,1)+'/'+fmt_vn(scale,0)+' · ' if f is not None and scale else 'FA: chưa đủ dữ liệu · ')+('Định giá tham khảo: '+' · '.join(fields)+' · ' if fields else '')+'Cần đối chiếu định giá, FA và triển vọng trước khi kết luận nắm giữ dài hạn.'
    long=(long[0],long[1],long[2]+' '+context)
    return {'Ngắn hạn':short,'Trung hạn':mid,'Dài hạn':long}

COLORS={'green':'#36bb8a','red':'#ed7887','amber':'#d9b56c','gray':'#9aa7b6'}

def views_html(views, *, ma_notes=None):
    from ma_horizon_v3202 import note_html
    items=[]
    for name,(label,color,detail) in views.items():
        items.append(f'<div class="min311-view" data-tone="{escape(color,quote=True)}"><div class="min311-muted">{escape(name.upper())}{note_html((ma_notes or {}).get(name))}</div><b class="min311-status" style="color:{COLORS[color]}">{escape(label)}</b><div class="min311-detail">{escape(detail)}</div></div>')
    summary=' · '.join(name+': '+v[0].lower() for name,v in views.items())
    return '''<style>.min311-views{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,190px),1fr));gap:6px}.min311-view{border:1px solid var(--line,#374253);border-radius:7px;padding:8px;font-size:12px;line-height:1.45}.min311-view b{font-size:14px}.min311-muted{color:var(--muted,#9aa7b6);font-size:11px}.min311-view .min311-muted:has(.min3202-ma-note){color:var(--txt,inherit);font-size:12px;font-weight:700;line-height:1.45}.min311-summary{font-size:13px;margin-top:6px}</style>'''+ '<div class="min311-views">'+''.join(items)+'</div>'

def trading_rows(plan,frames,*,fresh=True):
    p=plan or {}; state=plan_status(p)
    if not fresh or frame_direction(frames,'D')!=1 or state in ('weak','invalid','none'):return 'Chưa xác nhận thiết lập trading',[]
    e=number(p.get('entry'));s=number(p.get('stop'))
    if state in ('watch','extended'):
        return ('Chưa kích hoạt · chờ xác nhận' if state=='watch' else 'Đã chạy xa · tránh đuổi'),([('Giá kích hoạt tham chiếu',fmt_vn(e,2))] if e is not None and e>0 else [])
    # Reuse the same existing setup entry/stop/targets, not ATR forecast of another model.
    rows=[('Điểm tham chiếu',fmt_vn(e,2)),('Mức vô hiệu',fmt_vn(s,2))]
    for key,label in [('t1','Mốc 2R'),('t2','Mốc 3R')]:
        t=number(p.get(key))
        if t is not None and t>e:rows.append((label,fmt_vn(t,2)))
    return 'Thiết lập còn hiệu lực · không phải lệnh mới',rows

def render_views(st,frames,ma_states,plan,*,fresh=True,valuation=None,fa=None,show_context=True,ma_notes=None):
    from stock_trading_context_v3111 import from_daily,render_context
    ctx=from_daily((frames.get('D') or {}).get('g')) if fresh else None
    views=horizon_views(frames,ma_states,plan,fresh=fresh,valuation=valuation,fa=fa,price_ctx=ctx)
    if ctx:
        from stock_trading_context_v3111 import caution_at_resistance
        label,color,detail=views['Ngắn hạn']
        if caution_at_resistance(ctx):
            detail='Đang kiểm định kháng cự '+fmt_vn(ctx['resistance'],2)+'; chưa xác nhận giữ vùng giá. Không mua đuổi.'
            views['Ngắn hạn']=(label,'amber' if color=='green' else color,detail)
    # Numeric FA/valuation context already appears alongside the summary.
    long=views['Dài hạn'];views['Dài hạn']=(long[0],long[1],long[2].split(' FA ')[0].split(' FA:')[0])
    st.html(views_html(views, ma_notes=ma_notes))
    # Display the context directly, never an entry/stop/2R/3R card on the overview.
    if not show_context:return ctx
    if ctx:
        render_context(st,ctx)
    else:
        st.caption('Vị trí giá: chưa đủ dữ liệu Ngày cập nhật để xác định hỗ trợ, kháng cự và hai kịch bản.')


def chart_identity(fig,code,name,tf,date,*,mobile=False,ma_html=""):
    """Plotly annotation belongs to exported figure (camera), not surrounding DOM."""
    import textwrap
    label=str(code)+(' · '+str(name) if name else '')
    lines=textwrap.wrap(label,width=33 if mobile else 73,break_long_words=True,break_on_hyphens=False) or [str(code)]
    # Existing metrics/brand annotations may exist on intraday charts. Add above them, not on top.
    # Only the app-generated, escaped numeric MA fragments are passed here.
    # One line on desktop; two values per line on narrow mobile viewports.
    ma_parts=ma_html.replace('<br>',' &nbsp; ').split(' &nbsp; ') if ma_html else []
    per_line=2 if mobile else 7
    ma_lines=[' &nbsp; '.join(ma_parts[i:i+per_line]) for i in range(0,len(ma_parts),per_line)]
    suffix=''.join('<br>'+line for line in ma_lines)
    margin=fig.layout.margin;old_top=int(margin.t or 0);extra=35+17*len(lines)+18*len(ma_lines)
    shifts=[int(a.yshift or 0) for a in fig.layout.annotations if a.xref=='paper' and a.yref=='paper' and a.y==1]
    yshift=max([0]+shifts+[old_top-24])+12
    fig.add_annotation(xref='paper',yref='paper',x=0,y=1,xanchor='left',yanchor='bottom',yshift=yshift,showarrow=False,align='left',text='<b>'+'<br>'.join(escape(x) for x in lines)+'</b><br>'+escape({'D':'1D','W':'1W','M':'1M'}.get(str(tf),str(tf))+' · Dữ liệu '+str(date)+' · MIN CHỨNG KHOÁN')+suffix,font=dict(size=12 if mobile else 14))
    fig.update_layout(height=int(fig.layout.height or 500)+extra,margin=dict(t=old_top+extra,autoexpand=True))
    return fig


def chart_config(config,code,tf):
    import re
    filename=re.sub(r'[^A-Za-z0-9_-]','_',f'MIN_Trading_{code}_{tf}')
    return {**config,'toImageButtonOptions':{'format':'png','filename':filename,'scale':2}}


def anchor(st,ident):
    st.html(f'<span id="min311-{escape(ident,quote=True)}" style="display:block;min-height:1px;scroll-margin-top:125px"></span>')

def nav(st,items):
    st.html('<style>.min311-nav{display:flex;flex-wrap:wrap;gap:5px 14px;font-size:12px;padding:4px 0}.min311-nav a{color:var(--txt,#dbe5ef);text-decoration:none;border-bottom:1px solid var(--line,#465366)}.min311-nav a:hover{text-decoration:underline}</style><nav class="min311-nav" aria-label="Điều hướng trong trang">'+''.join(f'<a href="#min311-{escape(k,quote=True)}">{escape(v)}</a>' for k,v in items)+'</nav>')


LAYER_GROUPS=(
    ('Xu hướng',('Dual Ichimoku','Giá MA (D/W/M)','MA20','EMA 50/200','Supertrend','Hull Suite','Bollinger')),
    ('Vùng giá & tín hiệu',('Dự báo','Tín hiệu quá khứ','Vùng giá','Wyckoff')),
    ('Khối lượng & sức mạnh',('Khối lượng','VNINDEX','RS vs VNINDEX')),
    ('Động lượng',('MACD','RSI','StochRSI')),
)

def layer_groups(options):
    groups=[(label,[x for x in items if x in options]) for label,items in LAYER_GROUPS]
    remaining=[x for x in options if not any(x in a for _,a in groups)]
    if remaining:groups.append(('Khác',remaining))
    return [(l,a) for l,a in groups if a]


def render_layer_controls(st,options,key,defaults):
    """Persistent aggregate state; callbacks update only non-button widget state before render."""
    groups=layer_groups(options)
    keys=[key+'_group_'+str(i) for i in range(len(groups))]
    selected=st.session_state.get(key,defaults)
    selected=[x for x in selected if x in options] if selected is not None else []
    st.session_state[key]=selected
    def sync():
        combined={x for k in keys for x in (st.session_state.get(k) or [])}
        st.session_state[key]=[x for x in options if x in combined]
    for k,(_,items) in zip(keys,groups):
        st.session_state[k]=[x for x in selected if x in items]
    cols=st.columns(2)
    for i,((label,items),k) in enumerate(zip(groups,keys)):
        with cols[i%2]:
            if hasattr(st,'pills'):
                st.pills(label,items,selection_mode='multi',key=k,on_change=sync)
            else:
                st.multiselect(label,items,key=k,on_change=sync)
    return list(st.session_state[key])
