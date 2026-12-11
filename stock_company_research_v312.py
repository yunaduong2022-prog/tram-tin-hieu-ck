"""Read-only company research. No signal, FA grade or forecast changes."""
from datetime import date
from statistics import median
from stock_foundation_v310 import number,fmt_vn
import research_data_v301 as R

FIELDS=('revenue_vnd','parent_profit_vnd','profit_vnd')
LABELS=('Doanh thu','LNST công ty mẹ','LNST hợp nhất')

def comparable_ytd(rows,asof):
    """Latest published complete quarter; match same quarter count, never fill gaps."""
    by={};bad=set()
    for row in rows:
        try:
            y,q=map(int,row['period'].split('-Q'));end=date(y,q*3,(31,30,30,31)[q-1]);pub=date.fromisoformat(row['published'][:10])
            if q not in (1,2,3,4) or not end<=pub<=asof:continue
        except (ValueError,TypeError,KeyError,IndexError):continue
        key=(y,q);v=tuple(number(row.get(k)) for k in FIELDS)
        if key in by and by[key]!=v:bad.add(key)
        by[key]=v
    if not by:return []
    y,q=max(by);out=[]
    for i,k in enumerate(FIELDS):
        ks=[(year,j) for year in (y,y-1) for j in range(1,q+1)]
        if any(p in bad or p not in by or by[p][i] is None for p in ks):continue
        a,b=[sum(by[(year,j)][i] for j in range(1,q+1)) for year in (y,y-1)]
        out.append(dict(key=k,label=LABELS[i],year=y,quarter=q,current=a,prior=b,yoy=(a/b-1)*100 if b>0 else None))
    return out

def earnings_comment(rows,quarter_yoy):
    p=next((r for r in rows if r['key']=='parent_profit_vnd'),None)
    q=number(quarter_yoy.get('parent_profit_vnd'))
    if not p or p['yoy'] is None or q is None:return ''
    y=p['yoy'];label=f"{p['quarter']*3}T/{p['year']}"
    msg=f"LNST mẹ quý gần nhất {fmt_vn(q,2,True)}% YoY; lũy kế {label} {fmt_vn(y,2,True)}% YoY. "
    if q<y<0:msg+='Mức giảm của quý sâu hơn lũy kế; cần đối chiếu nền so sánh và thời điểm ghi nhận.'
    elif q<0<=y:msg+='Quý suy giảm nhưng lũy kế không giảm; chưa thể suy ra xu hướng cả năm từ một quý.'
    elif q>y>=0:msg+='Tăng trưởng quý cao hơn lũy kế; cần kiểm tra tính bền vững.'
    elif q>=0>y:msg+='Quý phục hồi nhưng lũy kế vẫn giảm.'
    else:msg+='Theo dõi các kỳ tiếp theo, không ngoại suy cả năm.'
    return msg

def render_ytd(st,rows,asof,quarter_yoy):
    from stock_profile_ui_v3062 import facts_html
    data=comparable_ytd(rows,asof)
    if not data:return
    st.html(facts_html([(f"{r['label']} · {r['quarter']*3}T/{r['year']}",fmt_vn(r['current']/1e9,2)+' tỷ'+(' · '+fmt_vn(r['yoy'],2,True)+'% YoY' if r['yoy'] is not None else '')) for r in data if r['key']!='profit_vnd'])) if any(r['key']!='profit_vnd' for r in data) else None
    text=earnings_comment(data,quarter_yoy)
    if text:st.markdown(text)
    st.caption('Vietcap · cộng các quý riêng cùng kỳ; chưa đối chiếu BCTC gốc. YoY chỉ tính khi mẫu số dương.')
    with st.expander('Lũy kế cùng kỳ · chi tiết'):
        st.dataframe([{'Chỉ tiêu':r['label'],'Kỳ':f"{r['quarter']*3}T/{r['year']}",'Hiện tại (tỷ)':fmt_vn(r['current']/1e9),'Cùng kỳ (tỷ)':fmt_vn(r['prior']/1e9),'YoY':fmt_vn(r['yoy'],2,True)+'%' if r['yoy'] is not None else '—'} for r in data],hide_index=True,use_container_width=True)

# A structured extraction of the exact existing, dated IDICO profile; fail closed if source changes.
def idc_profile(official):
    if not official or official.get('source')!='IDICO' or official.get('published')!='2026-11-11':return None
    text=official.get('text','')
    if not all(s in text for s in ('14 khu công nghiệp','hơn 4.500 ha','khoảng 63% doanh thu thuần 9 tháng đầu năm 2026','khoảng 1.400 ha','2027–2030')):return None
    return {'count':14,'area':4500,'planned':1400,'services':63,'period':'9T/2026','source':official['source'],'date':official['published'],'url':official['url']}

def render_profile(st,code,official):
    from stock_profile_ui_v3062 import facts_html
    p=idc_profile(official) if code=='IDC' else None
    if not p:
        # Exact, dated source text already present in the official profile registry.
        rules={'FPT':('FPT','2026-10-21','khối Công nghệ chiếm 89% doanh thu',89,'Khối Công nghệ'),
               'HPG':('Hòa Phát','2026-10-29','thép đóng góp 97% doanh thu',97,'Thép')}
        rule=rules.get(code)
        if not rule or official.get('source')!=rule[0] or official.get('published')!=rule[1] or rule[2] not in official.get('text',''):return False
        st.markdown(official['text'])
        import plotly.graph_objects as go
        fig=go.Figure(go.Pie(labels=[rule[4],'Doanh thu còn lại'],values=[rule[3],100-rule[3]],hole=.68,marker_colors=['#299e85','#7396c2'],textinfo='percent',sort=False))
        fig.update_layout(height=175,margin=dict(l=4,r=4,t=4,b=4),legend=dict(orientation='h',y=-.05))
        st.markdown('**Cơ cấu doanh thu · 9T/2026**')
        st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False},key='min312_mix_'+code)
        st.caption('Phần còn lại tính theo 100% trừ tỷ trọng đã công bố; không nội suy từng mảng.')
        return True
    st.markdown('Phát triển và cho thuê hạ tầng khu công nghiệp, kết hợp điện, nước, dịch vụ và BOT.')
    st.html(facts_html([('Danh mục KCN','14'),('Tổng diện tích','> 4.500 ha'),('Quỹ đất mới dự kiến 2027–2030','~ 1.400 ha')]))
    import plotly.graph_objects as go
    fig=go.Figure(go.Pie(labels=['Điện, nước, dịch vụ và BOT','Doanh thu còn lại'],values=[63,37],hole=.68,marker_colors=['#299e85','#7396c2'],textinfo='percent',sort=False))
    fig.update_layout(height=175,margin=dict(l=4,r=4,t=4,b=4),legend=dict(orientation='h',y=-.05),separators=',.')
    st.markdown('**Cơ cấu doanh thu thuần · 9T/2026 (xấp xỉ)**')
    st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False},key='min312_mix_'+code)
    st.caption('37% là phần còn lại tính theo 100% trừ nhóm 63%; chưa phân tách từng mảng. Kế hoạch quỹ đất không phải diện tích đã khai thác.')
    return True

SECTORS={
 'kcn':('FDI, quỹ đất thương phẩm, pháp lý, bàn giao và tỷ lệ lấp đầy.','Lãi suất ảnh hưởng hai chiều đến tiền gửi, nợ vay, chi phí đầu tư và quyết định mở rộng của khách thuê.'),
 'housing':('Pháp lý, mở bán, thu tiền và bàn giao dự án.','Chi phí vay và khả năng tiếp cận tín dụng mua nhà ảnh hưởng cả cung lẫn cầu.'),
 'bank':('NIM, CASA, chất lượng tín dụng, nợ xấu và dự phòng.','Lãi suất liên ngân hàng phản ánh chi phí vốn ngắn hạn, không đồng nhất với NIM hoặc lãi suất huy động khách hàng.'),
 'broker':('Thanh khoản, dư nợ margin, tự doanh và chất lượng tài sản.','Chi phí vốn và thanh khoản có thể ảnh hưởng lợi nhuận môi giới và cho vay.'),
 'retail':('Sức mua, doanh thu cùng cửa hàng, tồn kho và mùa vụ.','Lạm phát và chi phí tín dụng có thể ảnh hưởng sức mua và vốn lưu động.'),
 'technology':('Hợp đồng ký mới, thị trường nước ngoài, nhân sự và biên lợi nhuận.','Tỷ giá ảnh hưởng tùy cơ cấu doanh thu, chi phí và phòng hộ.'),
 'manufacturing':('Công suất, giá nguyên liệu, giá bán và nhu cầu đầu ra.','Lãi suất, tỷ giá và đầu tư công tác động khác nhau tùy sản phẩm và cơ cấu chi phí.')}

def macro_context(root,asof,sector):
    """Existing macro snapshot, not backtest data. Observation date is not publication date."""
    keys={'kcn':('INTERBANK_ON','CREDIT_YTD','USDVND_CENTRAL'),'housing':('INTERBANK_ON','CREDIT_YTD'),'bank':('INTERBANK_ON','CREDIT_YTD'),'broker':('INTERBANK_ON','CREDIT_YTD'),'retail':('CPI_OCT_YOY','CREDIT_YTD'),'technology':('USDVND_CENTRAL','IIP_10M'),'manufacturing':('IIP_10M','PUBLIC_INV_10M','USDVND_CENTRAL')}.get(sector,())
    out={};bad=set()
    for r in R.rows(root,'macro_vn.csv'):
        k=r.get('id');v=number(r.get('value'));url=R.source_url(r.get('source_url'))
        if k not in keys or v is None or not url or not r.get('source'):continue
        try:d=date.fromisoformat(r['asof'])
        except (ValueError,TypeError,KeyError):continue
        if d>asof:continue
        item=dict(id=k,value=v,day=d,label=r.get('label') or k,unit=r.get('unit',''),source=r['source'],url=url,period=r.get('period',''))
        if k not in out or d>out[k]['day']:out[k]=item;bad.discard(k)
        elif d==out[k]['day'] and item!=out[k]:bad.add(k)
    return [dict(out[k],stale=(asof-out[k]['day']).days>(7 if k in ('INTERBANK_ON','USDVND_CENTRAL') else 45)) for k in keys if k in out and k not in bad]

def render_macro(st,root,asof,sector):
    if sector not in SECTORS:return
    data=macro_context(root,asof,sector)
    st.markdown('**Bối cảnh vĩ mô & ngành**')
    st.write(SECTORS[sector][0]+' '+SECTORS[sector][1])
    if data:
        from stock_profile_ui_v3062 import facts_html
        st.html(facts_html([(r['label'],fmt_vn(r['value'])+' '+r['unit']+' · '+r['day'].strftime('%d/%m/%Y')+(' · Cần cập nhật' if r['stale'] else '')) for r in data]))
        st.caption('Nguồn dữ liệu vĩ mô sẵn có trong MIN Trading; ngày quan sát, không phải ngày công bố. Không suy ra lãi suất vay riêng doanh nghiệp.')
        with st.expander('Nguồn vĩ mô'):
            for r in data:st.markdown(f"[{r['source']} · {r['period']}]({r['url']})")
    else:st.caption('Chưa có dữ liệu vĩ mô phù hợp; chỉ hiển thị kênh tác động định tính.')

def review_flags(text):
    import re
    rules=[(r'không\s+(?:bị\s+ảnh hưởng|bị\s+bào mòn)','Khẳng định tác động tuyệt đối: cần đối chiếu chi phí vốn và phạm vi tác động.'),(r'rủi ro duy nhất','Không coi một rủi ro là duy nhất; cần rà soát rủi ro hoạt động và tài chính.'),(r'sẽ bùng nổ','Dự báo chắc chắn: cần ghi điều kiện và nguồn, phân biệt kế hoạch với kết quả.')]
    return [msg for pat,msg in rules if re.search(pat,text,re.I)]

def cashflow_comment(q):
    if not q:return ''
    c,p=number(q.get('cfo')),number(q.get('profit'))
    if c is None or p is None or p<=0:return ''
    if c<0:return '' # existing warning handles negative CFO
    return f'CFO bằng {fmt_vn(c/p*100)}% LNST hợp nhất TTM. '+('Dòng tiền kinh doanh thấp hơn lợi nhuận; theo dõi vốn lưu động và thời điểm thu tiền.' if c<p else 'Dòng tiền kinh doanh ít nhất bằng lợi nhuận cùng kỳ; vẫn cần kiểm tra biến động vốn lưu động.')

def cumulative_net(values):
    """No continuous cumulative figure if any session is missing."""
    nums=[number(v) for v in values]
    if not nums or any(v is None for v in nums):return []
    out=[];total=0
    for v in nums:total+=v;out.append(total)
    return out


def render_research_facts(st,code,root,asof,groups,rows,quarter_yoy):
    from stock_research_dashboard_v3064 import sector_rows,sector_key
    from stock_official_v3067 import profile
    from stock_workspace_v302 import quality
    from stock_sector_context_v312 import seasonality
    facts=[];watch=[]
    p=idc_profile(profile(code,root,asof)) if code=='IDC' else None
    if p:
        src=p['source']+' · '+p['date']
        facts.append(('Quỹ đất và dư địa phát triển', 'Danh mục 14 khu công nghiệp với tổng diện tích hơn 4.500 ha. Khoảng 1.400 ha dự kiến đưa vào khai thác từng bước 2027–2030; khả năng tạo doanh thu phụ thuộc tiến độ đầu tư, pháp lý, cho thuê và bàn giao. Đây là kế hoạch, không phải diện tích đã khai thác.',src))
        facts.append(('Nguồn doanh thu ngoài cho thuê đất', 'Điện, nước, dịch vụ và BOT chiếm khoảng 63% doanh thu thuần 9T/2026. Cơ cấu này giúp nhận diện thêm nguồn doanh thu ngoài bàn giao đất; cần đối chiếu biên lợi nhuận và dòng tiền từng mảng trước khi đánh giá độ ổn định.',src))
    for r in sector_rows(code,root,asof,sector_key(code,groups)):
        if 'chưa thực hiện' in r['metric'].casefold():facts.append((r['metric'],fmt_vn(r['value'])+' · '+r['period']+'. Đây là số dư tại thời điểm báo cáo; cần theo dõi điều kiện và tiến độ ghi nhận doanh thu. Không đồng nhất số dư với lợi nhuận tương lai.',r['source']+' · '+r['published']))
        else:facts.append((r['metric'],fmt_vn(r['value'])+' · '+r['period']+'. Chỉ tiêu đặc thù ngành, cần đối chiếu diễn biến qua các kỳ.',r['source']+' · '+r['published']))
    ytd=comparable_ytd(rows,asof);comment=earnings_comment(ytd,quarter_yoy)
    if comment:
        profit=next((x for x in ytd if x['key']=='parent_profit_vnd'),None)
        detail=comment
        if profit:detail+=' LNST mẹ lũy kế '+fmt_vn(profit['current']/1e9)+' tỷ so với '+fmt_vn(profit['prior']/1e9)+' tỷ cùng kỳ.'
        watch.append(('Xu hướng lợi nhuận',detail,'Vietcap · quý riêng, chưa đối chiếu BCTC gốc'))
    q=quality(code,root)
    from stock_foundation_v310 import cashflow_warning
    text=cashflow_warning(q) or cashflow_comment(q)
    if text:watch.append(('Chuyển hóa lợi nhuận thành tiền',text,'Bảng FA · '+q['period']))
    key=sector_key(code,groups)
    if key in SECTORS:
        watch.append(('Bối cảnh ngành & chi phí vốn',SECTORS[key][0]+' '+SECTORS[key][1],'Khung phân tích định tính'))
    season=seasonality(rows,asof)
    if key=='kcn' and len(season)>=3:
        peaks=sum(x['peak']==4 for x in season)
        detail=f"Q4 là quý LNST mẹ cao nhất trong {peaks}/{len(season)} năm hợp lệ; trung vị tỷ trọng Q4/cả năm {fmt_vn(median(x['q4'] for x in season),1)}%. "
        detail+=('Chưa thấy tập trung nhất quán vào Q4.' if peaks*3<2*len(season) else 'Có dấu hiệu tập trung vào Q4 trong mẫu, cần kiểm chứng thêm.')
        watch.append(('Tính mùa vụ và thời điểm bàn giao',detail+' Không ngoại suy lợi nhuận quý tới.','Vietcap · lịch sử quý riêng; loại năm thiếu quý, có quý lỗ hoặc tổng không dương'))
    if not facts and not watch:return
    from stock_reading_v313 import research_cards
    research_cards(st,facts,watch)
