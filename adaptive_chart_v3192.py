"""Stock EOD presentation only. Preserve trace data, shared axes and draw metadata."""
from html import escape
from math import isfinite


def pane_sizes(names, budget, mobile=False):
    """Volume is a thin strip flush against price; other panes share remaining space."""
    gaps=[0 if n=='volume' else 8 for n in names[1:]]
    available=budget-sum(gaps)
    volume=next((i for i,n in enumerate(names) if n=='volume'),None)
    count=len(names)-1-(volume is not None)
    vh=round(available*.15) if volume is not None else 0
    if count:
        each=min(100 if not mobile else 78, round((available-vh)*.27), max(1,(available-vh- (125 if mobile else 170))//count))
    else: each=0
    sizes=[available-vh-count*each]+[vh if n=='volume' else each for n in names[1:]]
    return sizes,gaps


def adaptive_rebalance(fig, *, mobile=False, code='', price=None, change='', color=''):
    import re
    from stock_foundation_v310 import number,fmt_vn
    axes=sorted([(k,fig.layout[k]) for k in fig.layout if re.fullmatch(r'yaxis\d*',k) and fig.layout[k].domain is not None],key=lambda kv:kv[1].domain[1],reverse=True)
    if not axes:return fig
    vol_ref=next((t.yaxis or 'y' for t in fig.data if t.type=='bar' and t.name=='Khối lượng'),None)
    vol_key='yaxis'+vol_ref[1:] if vol_ref else None
    names=['volume' if k==vol_key else 'price' if i==0 else 'indicator' for i,(k,_) in enumerate(axes)]
    # Fixed total height in each viewport mode, regardless of number of indicators.
    total=550 if mobile else 690
    top=int(fig.layout.margin.t or 0);bottom=int(fig.layout.margin.b or 0)
    # Keep header and bottom labels readable even on narrow displays.
    budget=total-top-bottom
    if budget<280: total=top+bottom+280;budget=280
    sizes,gaps=pane_sizes(names,budget,mobile)
    old=[];cursor=1.0
    for i,((k,ax),h) in enumerate(zip(axes,sizes)):
        prev=tuple(ax.domain); new=(max(0.,cursor-h/budget),cursor)
        old.append((prev,new));ax.domain=new
        if i<len(gaps):cursor=new[0]-gaps[i]/budget
        # Existing range/scale is retained; volume still has independent units.
        if k==vol_key:ax.update(showticklabels=False,showgrid=False)
    for a in fig.layout.annotations:
        if a.yref=='paper' and a.y is not None and 0<=a.y<1:
            for (lo,hi),(nl,nh) in old:
                if lo-1e-9<=a.y<=hi+1e-9 and hi>lo:
                    a.y=nl+(a.y-lo)/(hi-lo)*(nh-nl);break
    # Identity annotation already created by the existing export-aware helper.
    p=number(price)
    if p is not None and p>0:
        label=escape(str(code)); tone=color if re.fullmatch(r'#[0-9a-fA-F]{6}',str(color)) else 'inherit'
        for a in fig.layout.annotations:
            txt=str(a.text or '')
            if a.xref=='paper' and a.yref=='paper' and a.y==1 and txt.startswith('<b>'+label) and 'MIN TRADING' in txt:
                prefix=f'<b>{label} | <span style="color:{tone}">{escape(fmt_vn(p,2))}</span>'
                if change and not mobile:prefix+=f' <span style="color:{tone}">{escape(str(change))}</span>'
                a.text=prefix+txt[len('<b>'+label):]
                break
    fig.update_layout(height=total,showlegend=False,legend=dict(y=-max(.045,40/budget)))
    return fig
