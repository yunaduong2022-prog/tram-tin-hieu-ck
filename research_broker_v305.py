"""Read-only broker research, separate from technical and FA engines."""
from datetime import date
from statistics import median, mean
import research_data_v301 as R


def stamp(value):
    try: return date.fromisoformat(str(value))
    except (TypeError,ValueError): return None


def snapshot(targets,price=None,price_date=None,asof=None,max_age=180):
    asof=asof or date.today()
    # Existing adapter rejects unreviewed, malformed, future and non-HTTPS records.
    c=R.consensus(targets,asof=asof,max_age=max_age)
    px=R.number(price); day=stamp(price_date)
    valid_price=px is not None and px>0 and day is not None and 0<=(asof-day).days<=7
    rows=[]
    for t in c['rows']:
        # A report after the displayed EOD is not comparable to that EOD.
        gap=(t['target_vnd']/px-1)*100 if valid_price and stamp(t['date'])<=day else None
        rows.append(dict(t,age_days=(asof-stamp(t['date'])).days,gap=gap))
    # Do not describe a single broker as consensus. Do not mix incomparable price dates.
    return dict(rows=rows,average=mean(t['target_vnd'] for t in rows) if len(rows)>=2 else None,median=c['median'] if len(rows)>=2 else None,
                min=c['min'] if len(rows)>=2 else None,max=c['max'] if len(rows)>=2 else None,
                gap=(c['median']/px-1)*100 if len(rows)>=2 and all(t['gap'] is not None for t in rows) else None,
                price=px if valid_price else None,price_date=day,asof=asof,
                buy_count=sum(t.get('rating','').strip().upper() in {'MUA','BUY','KHẢ QUAN','OUTPERFORM'} for t in rows),
                rated_count=sum(bool(t.get('rating','').strip()) for t in rows))


def fmt(v,dec=0):
    return '—' if v is None else f'{v:,.{dec}f}'.translate(str.maketrans(',.','.,'))


def pct(v):
    return '—' if v is None else f'{v:+.1f}%'.replace('.',',')


def render_evidence(notes):
    import streamlit as st
    st.caption('Tóm tắt theo tài liệu đã đối chiếu; nhận định của nguồn, không phải tín hiệu mua/bán của hệ thống.')
    for col,key,label in zip(st.columns(2),('thesis','risks'),('Luận điểm đầu tư','Rủi ro cần theo dõi')):
        with col:
            with st.container(border=True):
                st.markdown('**'+label+'**')
                items=sorted(notes.get(key,[]),key=lambda x:x['date'],reverse=True)
                if not items: st.info('Chưa có thông tin phân tích phù hợp.')
                for i,r in enumerate(items,1):
                    st.markdown(f'**{i:02d}**')
                    st.text(r['text'])
                    st.caption(r['source']+' · '+r['date'])
                    st.markdown('[Xem nguồn]('+r['url']+')')
    if notes.get('catalysts'):
        with st.expander('Sự kiện và chất xúc tác đã ghi nhận'):
            for r in notes['catalysts']:
                st.text(r['text']); st.caption(r['source']+' · '+r['date']); st.markdown('[Xem nguồn]('+r['url']+')')


def render_targets(targets,price,price_date):
    import streamlit as st
    s=snapshot(targets,price,price_date)
    with st.container(border=True):
        st.markdown('**Định giá của các CTCK · báo cáo đã đối chiếu**')
        if not s['rows']:
            st.info('Chưa có giá mục tiêu được xác minh trong 180 ngày gần nhất.'); return
        c=st.columns(4)
        c[0].metric('Giá EOD (đ)',fmt(s['price']))
        c[1].metric('Trung vị mẫu (đ)',fmt(s['median']))
        c[2].metric('Chênh lệch tham chiếu',pct(s['gap']))
        c[3].metric('Số CTCK',len(s['rows']))
        if len(s['rows'])==1: st.caption('Chỉ có một CTCK; chưa đủ mẫu tính trung vị đồng thuận.')
        else: st.caption('Trung bình mẫu: '+fmt(s['average'])+' đ · Khoảng mục tiêu: '+fmt(s['min'])+' – '+fmt(s['max'])+' đ; trung vị chỉ trên các báo cáo đã thu thập.')
        st.caption(f"Mua/Khả quan: {s['buy_count']}/{s['rated_count']} báo cáo có khuyến nghị; {len(s['rows'])-s['rated_count']} chưa rõ khuyến nghị.")
        st.caption('Phiên giá: '+str(s['price_date'] or 'chưa rõ')+' · '+str(s['asof'])+' là ngày lọc báo cáo. Giá quá 7 ngày hoặc trước ngày báo cáo không dùng tính chênh lệch.')
        table=[{'CTCK':t['broker'],'Ngày báo cáo':t['date'],'Khuyến nghị':t.get('rating') or 'Chưa rõ','Mục tiêu (đ)':fmt(t['target_vnd']),'So với EOD':pct(t['gap']),'Phương pháp':t.get('method') or '—','Kỳ hạn':t.get('horizon') or '—'} for t in s['rows']]
        st.dataframe(table,hide_index=True,use_container_width=True)
        st.caption('Nguồn tổng hợp: '+ '; '.join(f"{t['broker']} ({t['date']})" for t in s['rows'])+'. Xem báo cáo gốc tại Sự kiện & nguồn.')
        st.caption('Mỗi CTCK chỉ lấy một mục tiêu gần nhất trong 180 ngày từ các báo cáo đã đối chiếu. Chưa bảo đảm thu đủ báo cáo mới nhất toàn thị trường. Mục tiêu gốc chưa tự điều chỉnh cổ tức, chia tách hay quyền mua; chênh lệch số học chỉ để tham khảo, không phải lợi nhuận dự kiến. Không phải khuyến nghị của MIN Chứng Khoán.')
