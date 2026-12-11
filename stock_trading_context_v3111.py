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
    elif c>=res-tol or h>=res:status='near_resistance'
    elif c<=sup+tol:status='near_support'
    return dict(status=status,close=c,resistance=res,support=sup,range_low=low,range_high=high,atr=atr,volume_ratio=ratio,retest=tested,near_resistance=(c<=res and (c>=res-tol or h>=res)))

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

def short_note(ctx):
    if ctx and ctx.get('status')=='retest' and ctx.get('near_resistance'):
        return 'Đang kiểm định đỉnh cũ, đồng thời sát cản kế tiếp; không mua đuổi.'
    return {'near_resistance':'Giá sát cản; không mua đuổi.','near_support':'Theo dõi phản ứng tại hỗ trợ.','middle':'Chờ vị trí giao dịch thuận lợi.', 'breakout':'Đóng cửa vượt cản, khối lượng xác nhận; theo dõi giữ nền.', 'above_unconfirmed':'Vượt cản nhưng chưa đủ xác nhận khối lượng.', 'retest':'Đang kiểm định đỉnh cũ; chưa kết luận retest thành công.', 'extended':'Giá xa mốc vừa vượt; tránh mua đuổi.', 'breakdown':'Giá dưới hỗ trợ; theo dõi rủi ro.'}.get((ctx or {}).get('status'),'')

def render_context(st,ctx):
    if not ctx:return
    from stock_profile_ui_v3062 import facts_html
    r,s,low=(fmt_vn(ctx[k],2) for k in ('resistance','support','range_low'))
    st.markdown('**Vị trí giá Ngày · '+LABELS[ctx['status']]+'**')
    st.html(facts_html([('Kháng cự tham chiếu',r),('Hỗ trợ tham chiếu',s),('Biên dưới 20 phiên trước',low)]))
    st.caption('Mốc từ đỉnh/đáy 20 phiên trước và swing đã xác nhận; nghìn đồng/CP (chỉ số: điểm).')
    if ctx['status']=='retest':st.caption('Mốc breakout đang kiểm định: '+fmt_vn(ctx['retest'],2))
    a,b=st.columns(2)
    with a:
        st.markdown('**Nếu vượt và giữ được kháng cự**')
        st.write('Theo dõi đóng cửa trên '+r+', khối lượng xác nhận và phản ứng retest; nhịp tăng có thể tiếp diễn.')
    with b:
        st.markdown('**Nếu không vượt hoặc mất vùng vừa vượt**')
        st.write('Có thể quay lại kiểm định '+s+'; nếu mất hỗ trợ, theo dõi biên dưới '+low+'. Không mặc định giá sẽ quay về đó.')
    st.caption('Đang nắm giữ: theo dõi phản ứng giá tại các mốc. Chưa có vị thế: tránh mua đuổi khi sát cản hoặc đã chạy xa; chờ xác nhận. Đây là kịch bản tham khảo, không phải lệnh mới.')
