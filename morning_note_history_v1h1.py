"""History selection and immutable snapshots for Morning Note, VN local time."""
from datetime import date, datetime, time
from pathlib import Path
import os

from morning_note_archive_v1b import load, eligible, snapshot, save_once


def cutoff_for(day, now):
    from morning_note_v1 import VN
    from morning_note_twostage_v1j2 import cutoff
    return min(cutoff(day), now.astimezone(VN))


def local_root():
    # Opt-in only. Public Streamlit visitors must not write repository files.
    value=os.environ.get('MIN_MN_LOCAL_ARCHIVE','').strip()
    return Path(value).expanduser() if value else None


def load_day(roots, day, now, *, include_manual=True):
    from morning_note_v1 import VN
    from morning_note_twostage_v1j2 import cutoff
    full=cutoff(day)
    if now<full:return None
    if include_manual:
        from morning_note_editions_v1j7 import load_editions
        for root in roots:
            editions=load_editions(root,day,now)
            if editions:return editions[0]
    for root in roots:
        if root is not None:
            result=load(root,day,full)
            if result is not None and result['cutoff']==full:
                return result
            # Late final is an explicit same-day V1J3 edition, not reconstruction.
            from morning_note_v1 import read_json
            from morning_note_twostage_v1j2 import at
            doc=read_json(Path(root)/f'{day}.json'); meta=doc.get('v1j3',{})
            try:
                observed=at(meta['morning_observed_at']); stamp=at(doc['cutoff']); created=at(doc['created_at'])
                if (meta.get('catchup') is True and meta['data_cutoff']==doc['cutoff'] and
                        full<stamp<=created<=now and stamp.date()==day and observed==stamp and created.date()==day):
                    late=load(root,day,now)
                    if late is not None:return late
            except (KeyError,ValueError,TypeError,AttributeError):pass
    return None


def history(roots, now):
    """List only validated saved notes; never invent a date or a headline."""
    from morning_note_v1 import VN, fmt, num,pct
    from morning_note_editor_v1h import clean_text
    from morning_note_history_v1h2 import _brief
    dates=set()
    for root in roots:
        if root is None:continue
        for p in list(Path(root).glob('????-??-??.json'))+list((Path(root)/'manual_editions_v1j7').glob('????-??-??')):
            try:d=date.fromisoformat(p.stem)
            except ValueError:continue
            if d<=now.astimezone(VN).date():dates.add(d)
    out={}
    for d in sorted(dates,reverse=True):
        r=load_day(roots,d,now)
        if r is None:continue
        q=r['quotes']['VNINDEX']; change=num(q.get('change'))
        story=next((x for k in ('company','macro','world') for x in r['groups'][k] if x.get('title')), {})
        title=story.get('title','Bản tin sáng')
        brief='VN-Index '+fmt(q['price'])+' điểm'
        if change is not None:brief+=' · '+('+' if change>0 else '')+fmt(change)+'%'
        summary=clean_text(story.get('summary','')) or _brief(r['facts'])
        if summary:brief+=' · '+summary
        points=num(q.get('points')); market_title=('VN-Index '+('tăng' if points>0 else 'giảm')+' '+fmt(abs(points))+' điểm') if points and round(points,2)!=0 else 'VN-Index đóng cửa tại '+fmt(q['price'])+' điểm'
        out[d]=dict(title=title,market_title=market_title,brief=brief,price=fmt(q['price']),change=pct(change),summary=_brief(r['facts']) or summary,status=r['status'],session=r['session'],saved=True,edition=r.get('edition'))
    return out


def default_day(entries,now):
    from morning_note_v1 import VN
    today=now.astimezone(VN).date()
    return today if today in entries else max(entries,default=today)


def can_save(day,cutoff,quotes,session,groups,ok,total,now):
    """Same completeness gate for historic reconstruction; no weekend inference.

    This does NOT prove that every item existed in precisely its present form at
    the historical cutoff. Reconstructed snapshots must retain that label.
    """
    from morning_note_v1 import VN
    from morning_note_twostage_v1j2 import cutoff as scheduled_cutoff
    if now<scheduled_cutoff(day) or day>now.astimezone(VN).date():return False
    return eligible(day,cutoff,quotes,session,groups,ok,total,scheduled_cutoff(day))


def persist(root,day,cutoff,quotes,session,facts,groups,status,now,research,health):
    if root is None:return None
    doc=snapshot(day,cutoff,quotes,session,facts,groups,status,now,research,health)
    from morning_note_opinion_v1j6 import owner_store,latest
    opinion=latest(owner_store(root),day)
    if opinion:doc.update(opinion=opinion['text'],opinion_version=opinion['version'],opinion_sha256=opinion['sha256'])
    return save_once(root,doc)


def select_day(st,entries,now):
    """Native controls for both EOD previews and saved notes."""
    from morning_note_v1 import VN
    today=now.astimezone(VN).date(); state=st.session_state
    if 'mn_h1_selected' not in state:state['mn_h1_selected']=default_day(entries,now)
    day=state['mn_h1_selected']
    if day>today:day=today;state['mn_h1_selected']=day
    def choose(d):
        state['mn_h1_selected']=d
        state['mn_h1_month']=d.month;state['mn_h1_year']=d.year
        state['mn_h1_calendar']=d
    def calendar_changed():choose(state['mn_h1_calendar'])
    def filter_changed():
        matching=[d for d in entries if d.year==state['mn_h1_year'] and d.month==state['mn_h1_month']]
        if matching:
            d=max(matching);state['mn_h1_selected']=d;state['mn_h1_calendar']=d
    with st.expander('Lịch sử bản tin',expanded=True):
        st.button('Bản tin hôm nay',key='mn_h1_today',on_click=choose,args=(today,),use_container_width=True)
        a,b=st.columns(2,gap='small')
        years=sorted({today.year,day.year,*[d.year for d in entries]},reverse=True)
        if state.get('mn_h1_year',day.year) not in years:state['mn_h1_year']=day.year
        month=a.selectbox('Tháng',list(range(1,13)),index=day.month-1,format_func=lambda x:f'Tháng {x}',key='mn_h1_month',on_change=filter_changed)
        year=b.selectbox('Năm',years,index=years.index(day.year),key='mn_h1_year',on_change=filter_changed)
        shown=[d for d in entries if d.month==month and d.year==year]
        if shown:
            with st.container(height=min(650,max(190,len(shown)*210)),border=False,key='min_mn_history_list'):
                # Native radio label = full clickable card, with keyboard accessibility.
                key=f'mn_h3_history_{year}_{month}'
                def label(d):
                    item=entries[d]
                    def safe(v):
                        import re
                        return re.sub(r'([\\`*_{}\[\]<>])',r'\\\1',str(v or '')).replace('\n',' ')
                    status=('Bản phục dựng · chưa duyệt' if 'phục dựng' in item['status'].casefold() else 'Đã lưu · chưa duyệt') if item.get('saved') else 'Dữ liệu EOD · chưa lưu bản tin'
                    from morning_note_editions_v1j7 import classify,OFFICIAL
                    if item.get('saved'):
                        status=classify(d,today,item)
                        if item.get('edition'):status+=' · phiên bản '+str(item['edition']['version'])
                    if item.get('draft'):status='Bản nháp riêng · chưa phát hành'
                    return f"{d:%d/%m/%Y}  \n**{safe(item.get('market_title') or item['title'])}**  \n**{safe(item.get('price',''))}** · {safe(item.get('change',''))}  \n{safe(item.get('summary') or item.get('brief'))}  \n{status}"
                def radio_changed():
                    if state.get(key) in entries:choose(state[key])
                if state.get(key)!=(day if day in shown else None):state[key]=day if day in shown else None
                st.radio('Chọn bản tin',shown,index=None,key=key,format_func=label,label_visibility='collapsed',on_change=radio_changed)
        else:st.caption('Chưa có dữ liệu phiên hoặc bản lưu trong tháng này.')
        st.date_input('Mở ngày khác / phục dựng',value=day,max_value=today,key='mn_h1_calendar',format='DD/MM/YYYY',on_change=calendar_changed)
        st.caption('Ngày chưa lưu hiển thị tóm tắt phiên trước từ EOD, không phải bản tin đã xuất bản. Chọn ngày để mở hoặc phục dựng.')
    return state['mn_h1_selected']
