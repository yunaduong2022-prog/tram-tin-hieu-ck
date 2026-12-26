"""PHR read-only financial pilot. Native charts use a scoped Vietcap CSV extract.
No external service access, no FA scoring, no extrapolated observations.
"""
from decimal import Decimal, InvalidOperation
from html import escape
from html.parser import HTMLParser
import re
import math
import unicodedata

VERSION = 'V3.3.0.18F1A'

def norm(s):
    return ' '.join(unicodedata.normalize('NFC',str(s)).replace('\xa0',' ').strip().casefold().split())

def quarter(s):
    s=norm(s)
    s=re.sub(r'^quý\s*', 'q', s)
    s=re.sub(r'^q\s+', 'q', s)
    m=re.fullmatch(r'q([1-4])\s*[/\-]\s*(20\d{2}|\d{2})',s)
    if m:
        q,y=int(m[1]),int(m[2]); return (y+2000 if y<100 else y,q)
    m=re.fullmatch(r'(20\d{2})\s*[-/]\s*q([1-4])',s)
    if m:return int(m[1]),int(m[2])
    return None

def label(q): return f'Q{q[1]}/{q[0]%100:02d}'

def decimal_vi(s):
    s=norm(s).replace('−','-').replace('–','-').replace(' ','')
    if s.startswith('(') and s.endswith(')'):s='-'+s[1:-1]
    # Vietnamese decimal comma; dot is thousands separator only.
    if not re.fullmatch(r'[+-]?(?:\d+|\d{1,3}(?:\.\d{3})+)(?:,\d+)?',s):return None
    try:
        d=Decimal(s.replace('.','').replace(',','.'))
        return d if d.is_finite() else None
    except InvalidOperation:return None

def number(v):
    try:
        n=Decimal(str(v));return n if n.is_finite() else None
    except (InvalidOperation,ValueError,TypeError):return None

def fmt(v):
    if v is None:return '—'
    return f'{v:,.1f}'.replace(',','@').replace('.',',').replace('@','.')

# Exact aliases only: never merge parent/net profit, CFO/YTD, or liabilities/borrowings.
METRICS={
 'assets':('Tổng tài sản',('Tổng tài sản','Tổng cộng tài sản')),
 'current_assets':('Tài sản ngắn hạn',('Tài sản ngắn hạn','Tổng tài sản ngắn hạn')),
 'noncurrent_assets':('Tài sản dài hạn',('Tài sản dài hạn','Tổng tài sản dài hạn')),
 'cash':('Tiền và tương đương tiền',('Tiền và tương đương tiền','Tiền & tương đương tiền','Tiền và các khoản tương đương tiền')),
 'inventory':('Hàng tồn kho',('Hàng tồn kho','Tồn kho')),
 'receivables':('Phải thu ngắn hạn',('Các khoản phải thu ngắn hạn','Phải thu ngắn hạn')),
 'liabilities':('Nợ phải trả',('Nợ phải trả','Tổng nợ phải trả')),
 'equity':('Vốn chủ sở hữu',('Vốn chủ sở hữu','Tổng vốn chủ sở hữu','Tổng cộng vốn chủ sở hữu')),
 'current_liabilities':('Nợ ngắn hạn',('Nợ ngắn hạn','Tổng nợ ngắn hạn')),
 'noncurrent_liabilities':('Nợ dài hạn',('Nợ dài hạn','Tổng nợ dài hạn')),
 'borrowings':('Nợ vay',('Nợ vay tài chính','Tổng nợ vay','Nợ vay')),
 'revenue':('Doanh thu thuần',('Doanh thu thuần',)),
 'parent_profit':('LNST cổ đông mẹ',('LNST cổ đông mẹ','LNST công ty mẹ','LNST mẹ','Lợi nhuận sau thuế của cổ đông công ty mẹ')),
 'gross_profit':('Lợi nhuận gộp',('Lợi nhuận gộp','Lãi gộp','LN gộp')),
 'operating_profit':('LN thuần HĐKD',('LN thuần HĐKD','Lợi nhuận thuần từ hoạt động kinh doanh')),
 'other_profit':('Lợi nhuận khác',('Lợi nhuận khác','LN khác')),
 'pretax_profit':('Lợi nhuận trước thuế',('Lợi nhuận trước thuế','LNTT','Tổng lợi nhuận kế toán trước thuế')),
 'cogs':('Giá vốn',('Giá vốn','Giá vốn hàng bán')),
 'financial_expense':('Chi phí tài chính',('Chi phí tài chính',)),
 'selling':('Chi phí bán hàng',('Chi phí bán hàng',)),
 'admin':('Chi phí quản lý',('Chi phí quản lý','Chi phí quản lý doanh nghiệp','CP quản lý doanh nghiệp')),
 'interest':('Chi phí lãi vay',('Chi phí lãi vay','Lãi vay')),
 'cfo':('Tiền từ kinh doanh',('CFO','Lưu chuyển tiền thuần từ hoạt động kinh doanh','Lưu chuyển tiền thuần từ HĐKD','Tiền từ kinh doanh')),
 'cfi':('Tiền từ đầu tư',('CFI','Lưu chuyển tiền thuần từ hoạt động đầu tư','Lưu chuyển tiền thuần từ HĐĐT','Tiền từ đầu tư')),
 'cff':('Tiền từ tài chính',('CFF','Lưu chuyển tiền thuần từ hoạt động tài chính','Lưu chuyển tiền thuần từ HĐTC','Tiền từ tài chính')),
}
ALIAS={norm(a):k for k,(_,aliases) in METRICS.items() for a in aliases}
GROUPS=(
 ('Tài sản',('assets','cash','receivables','inventory','current_assets','noncurrent_assets'),'Nhìn quy mô tài sản, tiền và các khoản phải thu; không cộng chồng các chỉ tiêu.'),
 ('Nguồn vốn',('liabilities','equity','borrowings','current_liabilities','noncurrent_liabilities'),'Phân biệt nợ phải trả với nợ vay. Nợ vay là chỉ tiêu thành phần, không cộng thêm vào tổng nợ.'),
 ('Kết quả kinh doanh',('revenue','parent_profit'),'So sánh doanh thu với lợi nhuận của cổ đông công ty mẹ.'),
 ('Cơ cấu lợi nhuận',('gross_profit','operating_profit','other_profit','pretax_profit'),'Lợi nhuận thuần HĐKD có thể bao gồm tài chính và liên kết; không mặc định là lợi nhuận cốt lõi.'),
 ('Cơ cấu chi phí',('cogs','selling','admin','interest','financial_expense'),'Đọc riêng giá vốn, chi phí bán hàng, quản lý và lãi vay; không cộng trùng.'),
 ('Lưu chuyển tiền tệ',('cfo','cfi','cff'),'Chỉ hiển thị số riêng quý có kỳ xác định, không trộn số lũy kế từ đầu năm.'),
)

class Tables(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.tables=[];self.depth=0;self.table=None;self.row=None;self.cell=None;self.caption=None
    def handle_starttag(self,tag,attrs):
        if tag=='table':
            self.depth+=1
            if self.depth==1:self.table={'rows':[],'caption':''};self.row=None;self.cell=None
        if self.depth!=1:return
        if tag=='caption':self.caption=[]
        if tag=='tr':self.row=[]
        if tag in ('th','td') and self.row is not None:self.cell=[[],dict(attrs)]
    def handle_data(self,data):
        if self.depth!=1:return
        if self.cell is not None:self.cell[0].append(data)
        if self.caption is not None:self.caption.append(data)
    def handle_endtag(self,tag):
        if self.depth==1:
            if tag in ('th','td') and self.cell is not None and self.row is not None:
                content,attrs=self.cell;self.row.append((' '.join(' '.join(content).split()),attrs));self.cell=None
            if tag=='tr' and self.row is not None:self.table['rows'].append(self.row);self.row=None
            if tag=='caption' and self.caption is not None:self.table['caption']=' '.join(self.caption);self.caption=None
            if tag=='table':self.tables.append(self.table);self.table=None;self.row=None;self.cell=None;self.caption=None
        if tag=='table' and self.depth:self.depth-=1

def tables(s):
    p=Tables();p.feed(s or '');return p.tables

UNIT_RE=r'(?<!\w)t[ỷỉ]\s+(?:đồng|vnd)(?!\w)'

def has_unit(s):return bool(re.search(UNIT_RE,norm(s)))

def strip_unit(s):
    return re.sub(r'\s*\('+UNIT_RE+r'\)\s*$', '', norm(s)).strip()


def incompatible(s):
    return bool(re.search(r'lũy kế|luỹ kế|\bttm\b|9 tháng|6 tháng|ytd|cả năm|dự báo|ước tính|kế hoạch',norm(s)))

def table_series(parts):
    """Strict extraction from *actual* named snapshot financial tables.
    Require explicit billion-VND units in table/caption/header (or each row label),
    exact quarter headers, no merged cells, no YTD/forecast labels, exact metric aliases.
    Ambiguous duplicate metric-period entries are discarded, not averaged.
    """
    observations={}; conflicts=set();audit=[]
    def add(k,q,v):
        if v is None:return
        key=(k,q)
        if key in observations and observations[key]!=v:conflicts.add(key)
        else:observations[key]=v
    def metric(text):
        return ALIAS.get(strip_unit(text))
    for name in ('earnings','quality','cash'):
        for t in tables(parts.get(name,'')):
            rows=t['rows']
            if not rows:continue
            header=[x[0] for x in rows[0]]
            audit.append({'section':name,'caption':t['caption'],'header':header,'row_labels':[r[0][0] for r in rows[1:] if r][:50]})
            if any(str(a.get('colspan','1'))!='1' or str(a.get('rowspan','1'))!='1' for r in rows for _,a in r):continue
            if incompatible(t['caption']) or any(incompatible(h) for h in header):continue
            units=has_unit(t['caption']) or has_unit(header[0])
            other_unit=re.compile(r'(?<!\w)(?:triệu|nghìn|ngàn)\s+(?:đồng|vnd)(?!\w)|(?<!\w)(?:đồng|vnd)\s*$',re.I)
            def wrong_unit(x):
                return bool(other_unit.search(norm(x))) and not has_unit(x)
            if wrong_unit(t['caption']) or wrong_unit(header[0]):continue
            # A: metric names in first column, quarter labels in headers.
            qs=[(i,quarter(strip_unit(h))) for i,h in enumerate(header) if i and quarter(strip_unit(h))]
            if qs and len({q for _,q in qs})==len(qs):
                for row in rows[1:]:
                    if len(row)!=len(header):continue
                    k=metric(row[0][0]);row_units=units or has_unit(row[0][0])
                    if not k or wrong_unit(row[0][0]):continue
                    for i,q in qs:
                        if (row_units or has_unit(header[i])) and not wrong_unit(header[i]):
                            add(k,q,decimal_vi(row[i][0]))
            # B: quarter in first column, named metrics in columns.
            else:
                ks=[(i,metric(h),units or has_unit(h)) for i,h in enumerate(header) if i and metric(h)]
                if len({k for _,k,_ in ks})!=len(ks):continue
                for row in rows[1:]:
                    if len(row)!=len(header):continue
                    q=quarter(row[0][0]);
                    if q:
                        for i,k,u in ks:
                            if u and not wrong_unit(header[i]):add(k,q,decimal_vi(row[i][0]))
    result={k:{} for k in METRICS}
    for (k,q),v in observations.items():
        if (k,q) not in conflicts:result[k][q]=v
    return result,audit,conflicts

def snapshot_series(parts,quarter_rows):
    # Canonical function used by original PHR quarterly chart; values in billion VND.
    result,audit,conflicts=table_series(parts)
    canonical={k:{} for k in ('revenue','parent_profit')}; seen=set();bad=set()
    for row in quarter_rows:
        if len(row)!=3:raise ValueError('Unexpected canonical quarter schema')
        q=quarter(row[0])
        if q is None:raise ValueError('Invalid canonical quarter')
        if q in seen:bad.add(q)
        seen.add(q)
        for k,v in zip(canonical,row[1:]):
            n=number(v)
            if n is not None:canonical[k][q]=n
    if bad:raise ValueError('Duplicate canonical quarter')
    for k,vals in canonical.items():
        for q,v in vals.items():
            if q in result[k] and result[k][q]!=v:conflicts.add((k,q))
        # Canonical source has priority only if no disagreement, not a second fabricated series.
        result[k]=dict(vals)
    for k,q in conflicts:result[k].pop(q,None)
    return result,audit,conflicts

def yoy(values,q):
    if q is None:return None
    a,b=values.get(q),values.get((q[0]-1,q[1]))
    if a is None or b is None or b<=0:return None
    return (a/b-1)*100

PALETTE=('#54c7ac','#80a8ed','#e6b55f','#dd8494','#9b8adf','#79b9cc')

def quarters_in(data,keys):
    qs=sorted({q for k in keys for q in data[k]})
    if not qs:return []
    # Calendar grid, preserve missing quarters between observations.
    end=qs[-1][0]*4+qs[-1][1]-1;start=max(qs[0][0]*4+qs[0][1]-1,end-7)
    return [(i//4,i%4+1) for i in range(start,end+1)]

def chart(data,keys,qs):
    active=[k for k in keys if any(q in data[k] for q in qs)]
    if not active or not qs:return ''
    values=[float(data[k][q]) for k in active for q in qs if q in data[k]]
    low=min(0,min(values));high=max(0,max(values));span=high-low
    if not span:low=-1;high=1;span=2
    low-=span*.07 if low<0 else 0;high+=span*.10
    w,h=640,205;left,right,top,bottom=62,16,14,32
    pw=w-left-right;ph=h-top-bottom
    def y(v):return top+(high-v)/(high-low)*ph
    zero=y(0);gap=pw/len(qs);bw=min(25,gap*.72/len(active));els=[]
    for v in (low,low+(high-low)/3,low+2*(high-low)/3,high):
        yy=y(v);els.append(f'<line x1="{left}" y1="{yy:.2f}" x2="{w-right}" y2="{yy:.2f}" stroke="var(--f18-line)"/><text x="{left-6}" y="{yy+4:.2f}" text-anchor="end">{escape(fmt(Decimal(str(v))))}</text>')
    for i,q in enumerate(qs):
        center=left+(i+.5)*gap
        els.append(f'<text x="{center:.2f}" y="{h-10}" text-anchor="middle">{label(q)}</text>')
        for j,k in enumerate(active):
            if q not in data[k]:continue
            v=data[k][q];xx=center+(j-(len(active)-1)/2)*bw-bw*.43;yy=y(float(v));height=abs(yy-zero)
            tip=escape(f'{label(q)} · {METRICS[k][0]}: {fmt(v)} tỷ đồng')
            if v==0:els.append(f'<line x1="{xx:.2f}" y1="{zero:.2f}" x2="{xx+bw*.86:.2f}" y2="{zero:.2f}" stroke="{PALETTE[j]}" stroke-width="3"><title>{tip}</title></line>')
            else:els.append(f'<rect x="{xx:.2f}" y="{min(yy,zero):.2f}" width="{bw*.86:.2f}" height="{height:.2f}" rx="1.5" fill="{PALETTE[j]}"><title>{tip}</title></rect>')
    els.append(f'<line x1="{left}" x2="{w-right}" y1="{zero:.2f}" y2="{zero:.2f}" stroke="var(--f18-muted)" stroke-width=".9"/>')
    legend=''.join(f'<span><i style="background:{PALETTE[j]}"></i>{escape(METRICS[k][0])}</span>' for j,k in enumerate(active))
    return '<svg role="img" aria-label="Biểu đồ giá trị theo quý, tỷ đồng" viewBox="0 0 640 205">'+''.join(els)+'</svg><div class="f18-legend">'+legend+'</div>'

def panel(data,title,keys,explanation):
    qs=quarters_in(data,keys); latest=qs[-1] if qs else None
    key=next((k for k in keys if latest in data[k]),None)
    val=data[key][latest] if key else None;change=yoy(data[key],latest) if key else None
    active=[k for k in keys if any(q in data[k] for q in qs)]
    info=(f'{escape(METRICS[key][0])} · {label(latest)}' if key else 'Chưa có dữ liệu quý đủ điều kiện')
    delta=('Chưa đủ dữ liệu so với cùng kỳ' if change is None else f'{"+" if change>0 else ""}{fmt(change)}% so với cùng kỳ')
    # Green/red are not used for YoY: higher costs/debt are not automatically favorable.
    coverage=' · '.join(f'{escape(METRICS[k][0])} {sum(q in data[k] for q in qs)}/{len(qs)} quý' for k in active)
    missing=[METRICS[k][0] for k in keys if k not in active]
    note=(f'<p class="f18-missing">Chưa có chuỗi: {escape(", ".join(missing))}.</p>' if missing else '')
    c=chart(data,keys,qs) if qs else '<div class="f18-empty">Chưa có chuỗi quý cùng đơn vị đã xác minh. Xem phần dữ liệu chi tiết bên dưới.</div>'
    detail=''
    if qs:
        th=''.join(f'<th>{label(q)}</th>' for q in qs)
        tr=''.join('<tr><th scope="row">'+escape(METRICS[k][0])+'</th>'+''.join(f'<td>{fmt(data[k].get(q))}</td>' for q in qs)+'</tr>' for k in active)
        detail='<details><summary>Xem số liệu theo quý</summary><div class="f18-scroll"><table><thead><tr><th>Chỉ tiêu (tỷ đồng)</th>'+th+'</tr></thead><tbody>'+tr+'</tbody></table></div></details>'
    return f'<article class="f18-panel"><h3>{escape(title)}</h3><div class="f18-info">{info}</div><strong>{fmt(val)}{" tỷ" if val is not None else ""}</strong><div class="f18-delta">{escape(delta)}</div>{c}<p class="f18-explain">{escape(explanation)}</p><p class="f18-coverage">{coverage}</p>{note}{detail}</article>'

CSS='''<style>
.min-f18{color:var(--f18-text);font-family:inherit;box-sizing:border-box;width:100%;min-width:0;margin:5px 0 14px}.min-f18 *{box-sizing:border-box}.min-f18 .f18-heading{background:var(--f18-gradient);border-left:3px solid var(--f18-accent);border-radius:8px;padding:10px 13px;font-weight:750;font-size:17px;margin:0 0 6px}.min-f18 .f18-source{font-size:12px;color:var(--f18-muted);margin:6px 0 12px}.min-f18 .f18-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;align-items:stretch}.min-f18 .f18-panel{min-width:0;background:var(--f18-card);border:1px solid var(--f18-line);border-radius:10px;padding:12px;overflow:hidden}.min-f18 .f18-panel h3{font-size:16px!important;font-weight:750;line-height:1.35;margin:0 0 8px!important;padding:0!important;color:var(--f18-text)!important}.min-f18 .f18-info,.min-f18 .f18-delta,.min-f18 .f18-coverage,.min-f18 .f18-missing{font-size:12px;color:var(--f18-muted);line-height:1.45}.min-f18 strong{font-size:24px;line-height:1.3;color:var(--f18-text);font-variant-numeric:tabular-nums}.min-f18 svg{display:block;width:100%;height:auto;margin:12px 0 2px;overflow:visible}.min-f18 svg text{font-size:11px;fill:var(--f18-muted);font-family:inherit}.min-f18 .f18-legend{display:flex;flex-wrap:wrap;gap:4px 10px;color:var(--f18-muted);font-size:11px}.min-f18 .f18-legend i{width:9px;height:9px;display:inline-block;margin-right:5px;border-radius:2px}.min-f18 .f18-explain{font-size:13px;line-height:1.45;margin:10px 0 4px}.min-f18 .f18-coverage,.min-f18 .f18-missing{margin:5px 0}.min-f18 .f18-empty{min-height:92px;border:1px dashed var(--f18-line);border-radius:6px;margin-top:12px;padding:12px;font-size:13px;color:var(--f18-muted);display:flex;align-items:center}.min-f18 details{border-top:1px solid var(--f18-line);margin-top:8px;padding-top:6px;font-size:12px}.min-f18 summary{cursor:pointer;color:var(--f18-accent);min-height:24px}.min-f18 summary:focus-visible{outline:2px solid var(--f18-accent)}.min-f18 .f18-scroll{overflow-x:auto;max-width:100%}.min-f18 table{border-collapse:collapse;width:100%;font-size:11px;margin:6px 0}.min-f18 th,.min-f18 td{padding:6px;border:1px solid var(--f18-line);white-space:nowrap;text-align:right}.min-f18 th:first-child{text-align:left}.min-f18 .f18-disclosure{margin-top:10px;font-size:12px;color:var(--f18-muted)}@media(max-width:760px){.min-f18 .f18-grid{grid-template-columns:minmax(0,1fr)}.min-f18 .f18-panel{padding:10px}}
</style>'''

def render_html(code,parts,rows,dark=True):
    if str(code).strip().upper()!='PHR':return ''
    data,_,conflicts=snapshot_series(parts,rows)
    if dark:theme='--f18-text:#eaf1f7;--f18-muted:#a9b8c7;--f18-card:linear-gradient(125deg,#243544,#202a38 72%);--f18-line:#445364;--f18-accent:#78d9c0;--f18-gradient:linear-gradient(105deg,#1b4c49,#1b2934 85%)'
    else:theme='--f18-text:#172b36;--f18-muted:#526776;--f18-card:linear-gradient(125deg,#e9f4f2,#f5f7fa 75%);--f18-line:#cedbdc;--f18-accent:#006b59;--f18-gradient:linear-gradient(105deg,#cce9df,#f0f5f3 85%)'
    body=''.join(panel(data,t,k,d) for t,k,d in GROUPS)
    return CSS+f'<div class="min-f18" style="{theme}"><div class="f18-heading">02 · Bức tranh tài chính — PHR</div><p class="f18-source">Snapshot tài chính WiData lưu trong MIN · kỳ BCTC ghi trên từng ô · tỷ đồng · so sánh cùng kỳ khi đủ dữ liệu. Không phải dữ liệu giá EOD.</p><div class="f18-grid">{body}</div><p class="f18-disclosure">Dấu — và khoảng trống là dữ liệu chưa có, không phải 0. Các cột là chỉ tiêu riêng, không phải tổng cơ cấu. {len(conflicts)} điểm dữ liệu mâu thuẫn bị loại. Bảng và nhận định chi tiết gốc được giữ bên dưới.</p></div>'

def native_figure(data,keys,qs,dark=True):
    import plotly.graph_objects as go
    colors = PALETTE if dark else ('#087e69','#345fa5','#9b6800','#b04160','#7456b6','#287e93')
    fg,grid,bg=('#eaf1f7','#425365','#202a38') if dark else ('#172b36','#cedbdc','#f4f8f7')
    fig=go.Figure()
    for j,k in enumerate(keys):
        if not any(q in data[k] for q in qs):continue
        ys=[float(data[k][q]) if q in data[k] else None for q in qs]
        fig.add_bar(name=METRICS[k][0],x=[label(q) for q in qs],y=ys,marker_color=colors[j],
                    customdata=[fmt(data[k].get(q)) for q in qs],
                    hovertemplate='%{x} · %{fullData.name}: %{customdata} tỷ đồng<extra></extra>')
        zeros=[label(q) for q,v in zip(qs,ys) if v==0]
        if zeros:
            fig.add_scatter(x=zeros,y=[0]*len(zeros),mode='markers',marker=dict(color=colors[j],size=7,symbol='line-ew'),
                            name=METRICS[k][0],showlegend=False,hovertemplate='%{x} · %{fullData.name}: 0 tỷ đồng<extra></extra>')
    fig.update_layout(barmode='group',height=315,margin=dict(l=55,r=12,t=12,b=70),
                      paper_bgcolor=bg,plot_bgcolor=bg,font=dict(color=fg,size=11),
                      legend=dict(orientation='h',yanchor='top',y=-.19,x=0),
                      xaxis=dict(type='category',categoryorder='array',categoryarray=[label(q) for q in qs],tickangle=0),
                      yaxis=dict(title='Tỷ đồng',gridcolor=grid,zeroline=True,zerolinecolor=grid,rangemode='tozero'),
                      separators=',.',hovermode='closest')
    return fig


def native_render(st,data,conflicts,dark=True,canonical_warning=False,source_info=None):
    st.markdown('### 02 · Bức tranh tài chính — PHR')
    st.caption(source_info or 'WiData · snapshot tài chính lưu trong MIN · tỷ đồng · kỳ BCTC ghi trên từng biểu đồ. Không phải dữ liệu giá EOD.')
    if canonical_warning:st.warning('Không đọc được chuỗi doanh thu/LNST mẹ chuẩn; chỉ hiển thị các bảng nguồn xác minh được.')
    for i in range(0,len(GROUPS),2):
        cols=st.columns(2)
        for j,(title,keys,explanation) in enumerate(GROUPS[i:i+2]):
            with cols[j]:
                with st.container(border=True):
                    st.markdown('**'+title+'**')
                    qs=quarters_in(data,keys)
                    if qs:
                        latest=qs[-1];key=next(k for k in keys if latest in data[k]);change=yoy(data[key],latest)
                        st.metric(METRICS[key][0]+' · '+label(latest),fmt(data[key][latest])+' tỷ',
                                  delta=None if change is None else fmt(change)+'% YoY',delta_color='off')
                        st.plotly_chart(native_figure(data,keys,qs,dark),use_container_width=True,theme=None,
                                        key=f'phr3318f1_fin_{i+j}',config={'displaylogo':False})
                        with st.expander('Xem số liệu theo quý'):
                            st.dataframe([{'Chỉ tiêu (tỷ đồng)':METRICS[k][0],**{label(q):fmt(data[k].get(q)) for q in qs}} for k in keys],hide_index=True,use_container_width=True)
                    else:st.info('Chưa có dữ liệu quý cùng đơn vị đã xác minh.')
                    missing=[METRICS[k][0] for k in keys if not any(q in data[k] for q in qs)]
                    if missing:st.caption('Thiếu chuỗi: '+', '.join(missing))
                    st.caption(explanation)
    st.caption(f'— / khoảng trống là chưa có dữ liệu, không phải 0. {len(conflicts)} điểm dữ liệu mâu thuẫn bị loại. Không cộng chồng chỉ tiêu thành phần.')


def snapshot_render(st,code,loaded,dark=True):
    if str(code).strip().upper()!='PHR':return False
    try:
        parts=loaded[1]
        data,audit,conflicts=table_series(parts)
    except (OSError,ValueError,TypeError,KeyError,IndexError,AttributeError):
        st.caption('Bức tranh tài chính: chưa đọc được snapshot; phần chi tiết gốc vẫn được giữ bên dưới.')
        return False
    warning=False
    try:
        from stock_research_premium_v3172 import financial_rows
        rows=financial_rows(parts['earnings'],'Quý')
        data,audit,conflicts=snapshot_series(parts,rows)
    except (OSError,ValueError,TypeError,KeyError,IndexError,ImportError,AttributeError):
        warning=True
    native_render(st,data,conflicts,dark,warning)
    return True


from pathlib import Path
import json
CSV_EXTRACT = Path(__file__).resolve().parent / 'research_financial_data' / 'phr_vietcap_quarterly.json'

def load_csv_series(path=None):
    path=CSV_EXTRACT if path is None else Path(path)
    manifest=json.loads(path.read_text(encoding='utf-8'))
    if (manifest['ticker'],manifest['unit'],manifest['period_kind'])!=('PHR','VND','QUARTER'):
        raise ValueError('Invalid financial data identity')
    if set(manifest['values'])!=set(METRICS):raise ValueError('Unexpected metrics')
    data={k:{} for k in METRICS}
    for k,series in manifest['values'].items():
        for period,raw in series.items():
            q=quarter(period)
            if q is None or q in data[k]:raise ValueError('Invalid quarter')
            val=number(raw)
            if val is None:raise ValueError('Invalid numeric value')
            data[k][q]=val/Decimal(1000000000)
    return data,manifest

def render(st,code,loaded,dark=True):
    if str(code).strip().upper()!='PHR':return False
    try:
        data,meta=load_csv_series()
    except (OSError,ValueError,TypeError,KeyError,AttributeError):
        st.warning('Không đọc được bộ CSV Vietcap PHR; hiển thị snapshot cũ nếu có. Không tự điền số liệu.')
        return snapshot_render(st,code,loaded,dark)
    info=(f"Vietcap · CSV do người dùng cung cấp · {meta['period_start']}–{meta['period_end']} · công bố gần nhất {meta['latest_public_date']} · tỷ đồng. Bản dữ liệu tĩnh, chưa tự cập nhật. Chi phí giữ dấu nguồn (âm là khoản chi).")
    native_render(st,data,set(),dark,source_info=info)
    st.caption('Bức tranh tài chính dùng một nguồn CSV thống nhất; bảng nghiên cứu WiData cũ phía dưới là nguồn riêng, chưa đối soát từng chỉ tiêu. Không sử dụng để thay đổi FA, định giá hay tín hiệu giao dịch.')
    return True
