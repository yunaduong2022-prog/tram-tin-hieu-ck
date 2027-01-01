"""Owner-only immutable opinion revisions, isolated from automated news.
Use the existing private stage Store locally or on R2. Public archive embeds a snapshot.
"""
from datetime import date, timedelta
from pathlib import Path
import os

MAX_CHARS=10000
MAX_LINES=100
MAX_REVISIONS=100
SAMPLE_29='Rủi ro thị trường: Áp lực giải chấp và bán chéo có thể khiến cung lan rộng, kể cả ở cổ phiếu không có tin xấu riêng. Khi nhiều mã nằm sàn, quá trình xử lý margin có thể kéo dài qua nhiều phiên.\nTín hiệu cần theo dõi: 1.503 điểm là vùng hỗ trợ tham chiếu, không phải đáy chắc chắn. Quan sát số mã giảm sàn thu hẹp, khả năng hấp thụ cung và sự đồng thuận phục hồi của nhóm dẫn dắt.\nChiến lược hành động: Chủ động kiểm soát margin; không hoảng loạn bán tháo, không vội bắt đáy. Chờ tín hiệu cân bằng và dòng tiền xác nhận. Ưu tiên bảo toàn vốn, giữ sức mua.'

def clean(text):
    if not isinstance(text,str):raise ValueError('Invalid opinion')
    text=text.replace('\r\n','\n').replace('\r','\n').strip()
    if len(text)>MAX_CHARS:
        raise ValueError(f'Quan điểm có {len(text):,} ký tự; tối đa {MAX_CHARS:,} ký tự.')
    lines=len(text.split('\n')) if text else 0
    if lines>MAX_LINES:
        raise ValueError(f'Quan điểm có {lines} dòng; tối đa {MAX_LINES} dòng, kể cả dòng trống.')
    if any(ord(c)<32 and c not in '\n\t' for c in text):
        raise ValueError('Quan điểm chứa ký tự điều khiển không hợp lệ.')
    return text

def history(store,day):
    from morning_note_twostage_v1j2 import digest,at
    day=date.fromisoformat(str(day)); rows=[]
    for i in range(1,MAX_REVISIONS+1):
        doc=store.get(day,f'opinion-{i:03}')
        if doc is None:break
        if doc.get('schema')!=1 or doc.get('date')!=str(day) or doc.get('version')!=i or doc.get('parent')!=(rows[-1]['sha256'] if rows else None) or doc.get('sha256')!=digest({k:v for k,v in doc.items() if k!='sha256'}):raise ValueError('Invalid opinion revision chain')
        at(doc['updated_at']);clean(doc['text']);rows.append(doc)
    return rows

def latest(store,day):
    rows=history(store,day)
    return rows[-1] if rows else None

def save(store,day,text,now,expected=None):
    from morning_note_twostage_v1j2 import digest,at
    day=date.fromisoformat(str(day));now=at(now);text=clean(text)
    if day>now.date()+timedelta(days=1):raise ValueError('Chỉ nhập đến ngày mai')
    prev=latest(store,day); parent=prev['sha256'] if prev else None
    if parent!=expected:raise ValueError('Quan điểm đã được sửa ở nơi khác; tải lại trước khi lưu.')
    if prev and prev['text']==text:return prev
    i=(prev['version'] if prev else 0)+1
    if i>MAX_REVISIONS:raise ValueError('Đã đạt giới hạn phiên bản')
    doc=dict(schema=1,date=str(day),version=i,parent=parent,text=text,updated_at=now.isoformat());doc['sha256']=digest(doc)
    store.put(day,f'opinion-{i:03}',doc)
    return doc

def owner_store(local):
    from morning_note_twostage_v1j2 import Store,r2_store
    # Private operator explicitly enables R2; never expose credentials in browser.
    if os.environ.get('MIN_MN_OPINION_R2')=='true':return r2_store()
    return Store(local=Path(local))

def final_opinion(store,archive,day):
    # CI uses the same private R2 stage store. Local rehearsal uses owner archive.
    from morning_note_twostage_v1j2 import Store
    base=getattr(store,'base',store)
    source=base if getattr(base,'s3',None) is not None else owner_store(archive)
    return latest(source,day)

def owner_editor(st,local,day,now,initial):
    if local is None or os.environ.get('MIN_MN_OWNER_EDIT')!='true':return initial,False
    with st.expander('Soạn Quan điểm thị trường | MIN (quản trị local)',expanded=False):
        st.caption('Tự do viết theo từng ngày; dùng **chữ đậm**, xuống dòng hoặc gạch đầu dòng (-). Lưu riêng từng phiên bản. Để trống và lưu để ẩn mục này. Chỉ bật trên localhost riêng.')
        chosen=st.date_input('Ngày áp dụng quan điểm',value=day,max_value=now.date()+timedelta(days=1),key=f'mn_opinion_day_{day}')
        store=owner_store(local); prev=latest(store,chosen)
        default=prev['text'] if prev else (initial if chosen==day else '')
        token=prev['sha256'] if prev else None
        # Outside the form: Streamlit updates the counter when text is committed
        # (e.g. on blur). Do not truncate pasted text; validate before saving.
        text=st.text_area('Quan điểm thị trường',value=default,height=340,key=f'mn_opinion_{chosen}_{token or "new"}')
        normalized=text.replace('\r\n','\n').replace('\r','\n').strip()
        count=len(normalized.split('\n')) if normalized else 0
        st.caption(f'{len(normalized):,}/{MAX_CHARS:,} ký tự · {count}/{MAX_LINES} dòng (tính cả dòng trống)')
        valid=True
        try:clean(text)
        except ValueError as exc:
            valid=False;st.warning(str(exc))
        submit=st.button('Lưu quan điểm',key=f'mn_opinion_save_{chosen}_{token or "new"}',disabled=not valid)
        if submit and valid:
            try:
                prev=save(store,chosen,text,now,expected=token)
                st.success('Đã lưu ngày '+str(chosen)+' · phiên bản '+str(prev['version']))
            except ValueError as exc:
                st.error(str(exc))
        if prev:
            st.caption('Phiên bản '+str(prev['version'])+' · '+prev['updated_at'])
            if st.checkbox('Xem lịch sử chỉnh sửa',key=f'mn_opinion_history_{chosen}'):
                for version in reversed(history(store,chosen)):
                    st.caption('Phiên bản '+str(version['version'])+' · '+version['updated_at'])
                    st.text(version['text'] or '(Đã ẩn nội dung)')
        current=latest(store,day) if chosen!=day else prev
        if current is None:return initial,False
        return current['text'],current['text']!=initial
