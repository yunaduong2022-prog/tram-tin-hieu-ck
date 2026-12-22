"""EOD price context only; no execution, FA, TA scoring or backtest changes."""
from stock_foundation_v310 import number, fmt_vn
from statistics import mean

H='Giá cao nhất'; L='Giá thấp nhất'; C='Giá đóng cửa'; V='Khối lượng khớp lệnh'

def price_context(rows):
    """Chronologically ordered daily bars. Prior levels exclude the evaluated bar.
    Fixed 20-day reference, confirmed 2-left/2-right pivots, ATR/volume heuristics.
    Returns None on incomplete/invalid input. No extrapolated price targets.
    """
    rows=list(rows)[-60:]
    if len(rows)<22:return None
    bars=[]
    for r in rows:
        h,l,c,v=(number(r.get(k)) for k in (H,L,C,V))
        if None in (h,l,c) or not 0<l<=c<=h:return None
        bars.append((h,l,c,v))
    def refs(i):
        prior=bars[i-20:i]; prev=prior[-1][2]
        high=max(b[0] for b in prior);low=min(b[1] for b in prior)
        piv_h=[];piv_l=[]
        for j in range(2,18):
            b=prior[j];others=prior[j-2:j]+prior[j+1:j+3]
            if all(b[0]>x[0] for x in others) and b[0]>=prev:piv_h.append(b[0])
            if all(b[1]<x[1] for x in others) and b[1]<=prev:piv_l.append(b[1])
        res=min([high]+piv_h);sup=max([low]+piv_l)
        atr=mean(max(b[0]-b[1],abs(b[0]-a[2]),abs(b[1]-a[2])) for a,b in zip(prior[-15:-1],prior[-14:]))
        vs=[b[3] for b in prior];avg=mean(vs) if all(v is not None and v>=0 for v in vs) else None
        return res,sup,low,high,atr,avg
    i=len(bars)-1;h,l,c,v=bars[i];res,sup,low,high,atr,avg=refs(i)
    if atr<=0 or res<=sup:return None
    tol=max(.5*atr,.005*c); ratio=v/avg if v is not None and v>=0 and avg and avg>0 else None
    status='middle';tested=None
    # Retest of a previous close/volume-confirmed breakout; no future bars.
    for j in range(i-1,max(19,i-6),-1):
        r,s,_,_,a,av=refs(j);bj=bars[j];vr=bj[3]/av if bj[3] is not None and av and av>0 else None
        if a>0 and bj[2]>r+max(.1*a,.001*bj[2]) and bars[j-1][2]<=r and vr is not None and vr>=1.5:
            if all(b[2]>=r for b in bars[j+1:i]) and l<=r+tol and c>=r and l>=r-tol:
                tested=r;break
    if c<sup-tol:status='breakdown'
    elif c>res+max(.1*atr,.001*c):
        status='extended' if c-res>2*atr else 'breakout' if ratio is not None and ratio>=1.5 else 'above_unconfirmed'
    elif tested is not None:status='retest'
    elif c<=sup+tol and (c<sup or abs(c-sup)<abs(c-res)):status='near_support'
    elif c>=res-tol:status='near_resistance'
    elif c<=sup+tol:status='near_support'
    return dict(status=status,close=c,resistance=res,support=sup,range_low=low,range_high=high,atr=atr,volume_ratio=ratio,retest=tested,near_resistance=(status!='near_support' and c<=res and c>=res-tol))

def from_daily(g):
    if g is None or getattr(g,'empty',True) or 'Ngày' not in g:return None
    tail=g.tail(60)
    dates=tail['Ngày']
    if dates.isna().any() or not dates.is_monotonic_increasing or dates.duplicated().any():return None
    return price_context(tail.to_dict('records'))

LABELS={
 'near_resistance':'TIỆM CẬN KHÁNG CỰ','near_support':'GẦN HỖ TRỢ','middle':'GIỮA VÙNG GIÁ',
 'breakout':'VƯỢT CẢN CÓ KHỐI LƯỢNG XÁC NHẬN','above_unconfirmed':'VƯỢT CẢN · CHƯA XÁC NHẬN',
 'retest':'ĐANG KIỂM ĐỊNH ĐỈNH CŨ','extended':'GIÁ XA MỐC VỪA VƯỢT','breakdown':'DƯỚI HỖ TRỢ'}

def caution_at_resistance(ctx):
    """Display warning on either side of the current resistance, independently of retest of an older level."""
    if not ctx:return False
    if ctx.get('near_resistance') or ctx.get('status')=='near_resistance':return True
    c,r,atr=(number(ctx.get(k)) for k in ('close','resistance','atr'))
    return (c is not None and r is not None and atr is not None and c>0 and atr>0
            and abs(c-r)<=max(.5*atr,.005*c))


def short_note(ctx):
    status=(ctx or {}).get('status')
    if status=='retest' and caution_at_resistance(ctx):
        return 'Đang kiểm định đỉnh cũ, đồng thời sát cản kế tiếp; không mua đuổi.'
    if status=='breakout' and caution_at_resistance(ctx):
        return 'Vừa vượt cản, chưa xác nhận giữ nền; không mua đuổi.'
    return {'near_resistance':'Giá sát cản; không mua đuổi.',
            'near_support':'Theo dõi phản ứng tại hỗ trợ.',
            'middle':'Giá trong vùng tham chiếu; chưa xác nhận hướng thoát vùng.',
            'breakout':'Đóng cửa vượt cản, khối lượng xác nhận; theo dõi giữ nền.',
            'above_unconfirmed':'Vượt cản nhưng chưa đủ xác nhận khối lượng; không mua đuổi.',
            'retest':'Đang kiểm định đỉnh cũ; chưa kết luận retest thành công.',
            'extended':'Giá xa mốc vừa vượt; tránh mua đuổi.',
            'breakdown':'Giá dưới hỗ trợ; theo dõi rủi ro.'}.get(status,'')


def context_scenarios(ctx):
    """Two conditional paths, not price targets or trade instructions."""
    r,s,low=(fmt_vn(ctx[k],2) for k in ('resistance','support','range_low'))
    status=ctx['status']
    lower='Nếu mất hỗ trợ '+s+', theo dõi biên dưới '+low+'.' if number(ctx['range_low'])<number(ctx['support']) else 'Nếu mất vùng hỗ trợ, cấu trúc giá có thể suy yếu thêm.'
    failure='Có thể quay lại kiểm định hỗ trợ '+s+'. '+lower
    if status=='breakdown':
        return (('Nếu lấy lại hỗ trợ','Theo dõi khả năng đóng cửa trở lại trên '+s+' và duy trì vùng giá; chưa xác nhận phục hồi bền vững.'),
                ('Nếu tiếp tục dưới hỗ trợ','Rủi ro điều chỉnh còn hiện hữu. '+('Theo dõi biên dưới '+low+' nếu chưa bị mất.' if number(ctx['close'])>number(ctx['range_low']) else 'Biên dưới tham chiếu đã bị chạm hoặc xuyên thủng; chưa xác định hỗ trợ thấp hơn.')))
    if status in ('near_support','middle'):
        return (('Nếu giữ được hỗ trợ','Nếu phản ứng tại '+s+' tích cực, giá có thể hồi phục trong vùng tham chiếu; theo dõi kháng cự '+r+'.'),
                ('Nếu mất hỗ trợ',lower+' Chưa mặc định giá sẽ về biên dưới.'))
    if status=='retest':
        old=number(ctx.get('retest'))
        if old is not None:
            mark=fmt_vn(old,2)
            if old>number(ctx['support']) and old<number(ctx['resistance']):
                failure='Có thể kiểm định lại mốc đã vượt '+mark+' trước; nếu mất mốc này, theo dõi hỗ trợ '+s+'. '+lower
            else:
                failure='Theo dõi khả năng giữ mốc đã vượt '+mark+'. '+failure
    return (('Nếu vượt và giữ được kháng cự','Theo dõi đóng cửa trên '+r+', khối lượng xác nhận và khả năng duy trì trên vùng vừa vượt; nhịp tăng có thể tiếp diễn.'),
            ('Nếu không vượt hoặc mất vùng vừa vượt',failure+' Không mặc định giá sẽ quay về các mốc này.'))


def render_context(st,ctx,*,compact=False,quote=None):
    if not ctx:return
    from stock_profile_ui_v3062 import facts_html
    r,s,low=(fmt_vn(ctx[k],2) for k in ('resistance','support','range_low'))
    st.markdown('**Vị trí giá & hai kịch bản**')
    st.markdown('**Vị trí giá Ngày · '+('KIỂM ĐỊNH KHÁNG CỰ HIỆN TẠI' if ctx['status']=='retest' and caution_at_resistance(ctx) else LABELS[ctx['status']])+'**')
    levels=[('Kháng cự tham chiếu',r),('Hỗ trợ tham chiếu',s),('Biên dưới 20 phiên trước',low)]
    if quote is not None:
        from technical_research_v3178 import levels_html
        code, header_price, metric, dark = quote
        st.html(levels_html(levels,current=(code,ctx.get('close'),header_price,metric,dark)))
    elif compact:
        from technical_research_v3178 import levels_html
        st.html(levels_html(levels))
    else:
        st.html(facts_html(levels))
    if compact and ctx.get('status')=='near_support':
        close,support=(number(ctx.get(k)) for k in ('close','support'))
        if close is not None and support is not None and close<support:
            st.caption('Giá đóng cửa dưới mốc hỗ trợ tham chiếu, nhưng còn trong vùng dung sai của hệ thống; chưa xác nhận mất hỗ trợ.')
    if ctx['status']=='retest' and number(ctx.get('retest')) is not None:
        st.caption('Mốc breakout trước đó đang kiểm định: '+fmt_vn(ctx['retest'],2)+'. Khác với kháng cự hiện tại.')
    if caution_at_resistance(ctx) or ctx['status'] in ('extended','above_unconfirmed'):
        st.warning('Không mua đuổi khi giá sát đỉnh cũ hoặc kháng cự, chưa xác nhận vượt và giữ được vùng giá. CÓ THỂ TRADING không đồng nghĩa mua ngay.')
    elif ctx['status']=='breakdown':
        st.warning('Giá dưới hỗ trợ; chưa có xác nhận phục hồi.')
    if compact and quote is not None:
        from technical_visual_v3204 import scenarios_html
        st.html(scenarios_html(context_scenarios(ctx)))
    else:
        a,b=st.columns(2)
        for col,(title,detail) in zip((a,b),context_scenarios(ctx)):
            with col:
                st.markdown('**'+title+'**')
                st.write(detail)
    st.caption('Đang nắm giữ: theo dõi phản ứng giá tại các mốc. Chưa có vị thế: chờ xác nhận, tránh mua đuổi. Kịch bản tham khảo, không phải tín hiệu vào lệnh.')
    with st.expander('Phương pháp xác định vùng giá',expanded=False):
        st.caption('Đỉnh/đáy 20 phiên trước và swing đã xác nhận; nghìn đồng/CP (chỉ số: điểm). Ngưỡng ATR và khối lượng mang tính thử nghiệm; không phải dự báo chắc chắn.')
