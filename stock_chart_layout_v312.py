"""EOD stock chart layout only; does not modify make_chart or traces."""
from stock_foundation_v310 import number

def preset_label(presets,layers):
    current=set(layers or [])
    return next((k for k,v in presets.items() if set(v)==current),'Tùy chỉnh')

def rebalance(fig,*,mobile=False):
    axes=[(k,fig.layout[k]) for k in fig.layout if k.startswith('yaxis') and fig.layout[k].domain is not None]
    axes.sort(key=lambda kv:kv[1].domain[1],reverse=True)
    if not axes:return fig
    vol_ref=next((t.yaxis or 'y' for t in fig.data if t.type=='bar' and t.name=='Khối lượng'),None)
    vol_key='yaxis'+vol_ref[1:] if vol_ref else None
    n=len(axes)-1
    # Fixed physical budget: price never squeezed when adding indicators.
    price=330 if mobile else 480
    sub=[(82 if mobile else 100) if k==vol_key else (100 if mobile else 115) for k,_ in axes[1:]]
    sizes=[price]+sub;gap=12 if mobile else 16;total=sum(sizes)+gap*n
    old=[];cursor=1.
    for (k,ax),h in zip(axes,sizes):
        prev=tuple(ax.domain);new=(max(0,cursor-h/total),cursor);old.append((prev,new));ax.domain=new;cursor=new[0]-gap/total
        if k==vol_key:
            vals=[v for t in fig.data if (t.yaxis or 'y')==vol_ref for x in (t.y if t.y is not None else []) if (v:=number(x)) is not None and v>=0]
            ax.update(rangemode='tozero',autorange=False,range=[0,max(1,max(vals,default=0)*1.12)],fixedrange=True)
    # Preserve subpanel annotation position in the resized domain.
    for a in fig.layout.annotations:
        if a.yref=='paper' and a.y is not None and 0<=a.y<1:
            for (lo,hi),(nl,nh) in old:
                if lo-1e-9<=a.y<=hi+1e-9 and hi>lo:
                    a.y=nl+(a.y-lo)/(hi-lo)*(nh-nl);break
    fig.update_layout(height=total+int(fig.layout.margin.t or 0)+int(fig.layout.margin.b or 0),legend=dict(y=-max(.045,40/total)))
    return fig
