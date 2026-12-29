"""Stock EOD presentation only. Preserve trace data, shared axes and draw metadata."""
from html import escape, unescape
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
    # V3195: enlarge only the export-aware identity, not the MA or indicator labels.
    p=number(price)
    if p is not None and p>0:
        label=escape(str(code)); tone=color if re.fullmatch(r'#[0-9a-fA-F]{6}',str(color)) else 'inherit'
        for a in fig.layout.annotations:
            txt=str(a.text or '')
            if a.xref=='paper' and a.yref=='paper' and a.y==1 and txt.startswith('<b>'+label) and ('MIN TRADING' in txt or 'MIN CHỨNG KHOÁN' in txt):
                # Keep existing escaped company name, data date, timeframe and MA fragments.
                tail=txt[len('<b>'+label):]
                company,sep,details=tail.partition('</b><br>')
                if not sep:
                    break  # unknown identity format: preserve it untouched
                company=company.removeprefix(' · ')
                base=int(a.font.size or (12 if mobile else 14))
                ticker_size=base+18 if not mobile else base+16
                price_size=base+10 if not mobile else base+8
                quote=(f'<b><span style="font-size:{ticker_size}px">{label}</span>'
                       f' <span style="font-size:{price_size}px;color:{tone}">{escape(fmt_vn(p,2))}</span></b>')
                company_plain=unescape(re.sub(r'<[^>]+>', '', company))
                # Long names use the same centered identity at a compact font size.
                centered=(not mobile and company and '<br' not in company.lower()
                          and len(company_plain)<=60 and len(str(code))<=8 and len(str(change))<=32
                          and a.yanchor=='bottom')
                delta_text=f'<span style="color:{tone};font-size:{base}px">{escape(str(change))}</span>' if change and not mobile else ''
                if centered:
                    company_size=base+6 if len(company_plain)<=32 else max(12,min(base+2,round(500/len(company_plain))))
                    delta=('&nbsp;'*3+delta_text) if delta_text else ''
                    a.text=quote+delta+'<br>'+details
                    # Independent paper-coordinate annotation: true horizontal center,
                    # not a variable-length string of spaces. Kept in PNG exports.
                    detail_lines=len(re.split(r'<br\s*/?>',details,flags=re.I))
                    fig.add_annotation(name='min3201-company',xref='paper',yref='paper',x=.5,y=1,
                        xanchor='center',yanchor='bottom',showarrow=False,
                        yshift=int(a.yshift or 0)+round(base*1.3*detail_lines)+2,
                        text=f'<b>{company}</b>',font=dict(size=company_size,color=a.font.color))
                    extra=round((ticker_size-base)*1.45)+4
                else:
                    delta=('&nbsp;'*3+delta_text) if delta_text else ''
                    company_line=f'<br>{company}' if company else ''
                    a.text=quote+delta+company_line+'<br>'+details
                    extra=round((ticker_size-base)*1.45 + base*1.45*bool(company_line))+4
                # Reserve only the necessary header height before allocating panes.
                fig.update_layout(margin=dict(t=int(fig.layout.margin.t or 0)+extra))
                break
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
    fig.update_layout(height=total,showlegend=False,legend=dict(y=-max(.045,40/budget)))
    return fig
