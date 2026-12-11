"""Narrow, per-symbol financial display. No FA/TA inputs or backtest changes."""
from datetime import date
from pathlib import Path
import research_data_v301 as R

FOLDER='financial_history_v3063'
VALUATION=('pe_vietcap','pe_ssi','pb_vietcap','pb_ssi')

def period_end(year,q):
    return date(year,q*3,(31,30,30,31)[q-1])

def window(asof,n=8):
    y,q=asof.year,(asof.month-1)//3+1
    k=y*4+q-1
    if asof<period_end(y,q):k-=1
    return [f'{i//4}-Q{i%4+1}' for i in range(k-n+1,k+1)]

def source_rows(code,root,filename,asof,valuation=False):
    code=R.symbol(code);selected={};bad=set()
    for r in R.rows(root,FOLDER+'/'+filename):
        if r.get('ticker')!=code:continue
        try:
            y=int(r['year_report' if valuation else 'year']);q=int(r['quarter_report' if valuation else 'quarter'])
            if q not in (1,2,3,4):continue
            end=period_end(y,q)
            if end>asof:continue
            if not valuation and r.get('period_kind')!='QUARTER':continue
            stamp=R.clean(r.get('period_date' if valuation else 'public_date'))
            if stamp:
                d=date.fromisoformat(stamp[:10])
                if d>asof or (not valuation and d<end):continue
            elif not valuation:continue # do not assume publication date
        except (KeyError,ValueError,TypeError,IndexError):continue
        period=f'{y}-Q{q}'
        if valuation:
            item={'period':period,'source_date':stamp[:10],**{k:R.number(r.get(k)) for k in VALUATION}}
        else:
            item={'period':period,'published':stamp[:10],**{k:R.number(r.get(v)) for k,v in [('revenue_vnd','isa3'),('parent_profit_vnd','isa22'),('profit_vnd','isa20')]}}
        fields=VALUATION if valuation else ('revenue_vnd','parent_profit_vnd','profit_vnd')
        if all(item[k] is None for k in fields):continue
        if period in selected and selected[period]!=item:bad.add(period)
        selected[period]=item
    return [selected[k] for k in sorted(selected) if k not in bad]

def quarters(code,root=R.ROOT,asof=None):
    asof=asof or date.today()
    return [r for r in source_rows(code,root,'quarterly.csv',asof) if r['period'] in window(asof)]

def valuations(code,root=R.ROOT,asof=None):
    asof=asof or date.today()
    rows=source_rows(code,root,'valuation.csv',asof,True)
    if not rows:return []
    last=rows[-1]['period'];end=period_end(int(last[:4]),int(last[-1]));by={r['period']:r for r in rows}
    return [by.get(p,{'period':p,'source_date':'',**dict.fromkeys(VALUATION)}) for p in window(end,12)]

def manual_targets(code,root=R.ROOT,asof=None):
    """Author-entered, not independently verified; keep separate from approved targets."""
    asof=asof or date.today();out=[];code=R.symbol(code)
    for r in R.rows(root,'stock_manual_targets_v3063/'+code+'.csv'):
        try:d=date.fromisoformat(R.clean(r.get('date')))
        except ValueError:continue
        target=R.number(r.get('target_vnd'));broker=R.clean(r.get('broker'));url=R.source_url(r.get('url'))
        if not broker or not url or target is None or target<=0 or not 0<=(asof-d).days<=180:continue
        out.append(dict(broker=broker,date=d.isoformat(),target_vnd=target,rating=R.clean(r.get('rating')),source='MIN Trading nhập thủ công',url=url))
    return out

def show_quarters(st,rows,asof,key,selection="8 quý"):
    import plotly.graph_objects as go
    from stock_onepage_v3060 import fmt
    from stock_research_dashboard_v3064 import annual_rows
    annual=selection=='Theo năm'
    if annual:
        rows=annual_rows(rows,asof);periods=[r['period'] for r in rows]
    else:
        periods=window(asof,{'4 quý':4,'8 quý':8,'12 quý':12}[selection]);rows=[r for r in rows if r['period'] in periods]
    by={r['period']:r for r in rows}
    with st.container(border=True):
        for col,k,label,color in zip(st.columns(2),('revenue_vnd','parent_profit_vnd'),('Doanh thu thuần (tỷ)','LNST công ty mẹ (tỷ)'),('#7396c2','#299e85')):
            values=[by.get(p,{}).get(k) for p in periods];values=[v/1e9 if v is not None else None for v in values]
            with col:
                st.markdown('**'+label+'**')
                if any(v is not None for v in values):
                    from stock_reading_v314 import chart_bar_colors
                    fig=go.Figure(go.Bar(x=periods,y=values,marker_color=chart_bar_colors(values,color),text=[fmt(v) if v is not None else '' for v in values],textposition='outside',cliponaxis=False,hovertemplate='%{x}: %{text} tỷ<extra></extra>'))
                    fig.update_layout(height=255,margin=dict(l=8,r=8,t=25,b=15),showlegend=False,separators=',.',xaxis=dict(type='category',categoryorder='array',categoryarray=periods,tickangle=-25),yaxis=dict(zeroline=True))
                    st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False},key=key+'_'+k)
                    from stock_reading_v313 import period_readout
                    insight=period_readout(periods,values)
                    if insight:st.caption(insight)
                else:st.caption('Chưa có dữ liệu.')
        n=sum(r.get('revenue_vnd') is not None and r.get('parent_profit_vnd') is not None for r in rows)
        st.caption('Cột vàng: kỳ có dữ liệu gần nhất; cột đỏ: giá trị âm. Màu vàng không biểu thị tăng trưởng.')
        st.caption(f'{n}/{len(periods)} '+('năm' if annual else 'quý')+' đủ hai chỉ tiêu · Vietcap · '+('tổng 4 quý riêng' if annual else 'quý riêng')+' · Tỷ đồng. Chưa đối chiếu BCTC gốc.')
        with st.expander('Chi tiết số liệu & ngày công bố'):
            st.caption('Nguồn Vietcap (isa3, isa22); VND quy đổi tỷ đồng, kỳ thiếu để trống. Chưa đối chiếu phạm vi hợp nhất với BCTC gốc.')
            st.dataframe([{'Quý':r['period'],'Ngày công bố':r.get('published','Tổng 4 quý'),'Doanh thu (tỷ)':r['revenue_vnd']/1e9 if r['revenue_vnd'] is not None else None,'LNST mẹ (tỷ)':r['parent_profit_vnd']/1e9 if r['parent_profit_vnd'] is not None else None} for r in rows],hide_index=True,use_container_width=True)

def show_valuations(st,rows,key,expanded=False):
    import plotly.graph_objects as go
    with st.expander('P/E, P/B theo kỳ báo cáo · Vietcap & SSI',expanded=expanded):
        for col,ratio in zip(st.columns(2),('pe','pb')):
            with col:
                fig=go.Figure()
                for src,c in [('vietcap','#7396c2'),('ssi','#d7ae65')]:
                    k=ratio+'_'+src;v=[r[k] for r in rows]
                    if any(x is not None for x in v):fig.add_scatter(x=[r['period'] for r in rows],y=v,mode='lines+markers',name=src.upper(),line=dict(color=c),connectgaps=False)
                if fig.data:
                    fig.update_layout(height=200,margin=dict(l=5,r=5,t=15,b=5),title=ratio[0].upper()+'/'+ratio[1].upper(),legend=dict(orientation='h'),xaxis=dict(type='category',tickangle=-40))
                    st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False},key=key+'_'+ratio)
                else:st.caption('Chưa có dữ liệu '+ratio.upper())
        st.caption('Nguồn: Vietcap & SSI, theo kỳ báo cáo. Phương pháp định giá có thể khác nhau giữa hai nguồn; chỉ tham khảo.')
        from stock_research_quality_v3068 import valuation_detail
        st.dataframe(valuation_detail(rows),hide_index=True,use_container_width=True)
