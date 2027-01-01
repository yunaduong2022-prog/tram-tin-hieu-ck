"""Local owner-reviewed editions. Never change the original archive or auto-publish."""
from pathlib import Path
from datetime import date
import os,re

OFFICIAL='Chính thức'
REVIEW='Chờ xác minh'
REVISED='Bản hiệu chỉnh'
REBUILT='Bản phục dựng'
DRAFT='Bản nháp'
LABELS={OFFICIAL:'CHÍNH THỨC',REVIEW:'CHỜ XÁC MINH',REVISED:'HIỆU CHỈNH · CHỜ CHỐT',REBUILT:'PHỤC DỰNG · CHỜ CHỐT',DRAFT:'BẢN NHÁP'}
SUFFIX={OFFICIAL:'',REVIEW:'_REVIEW',REVISED:'_REVISION',REBUILT:'_RECONSTRUCTED',DRAFT:'_DRAFT'}

def marker(state):return 'V1J7 STATUS='+state

def state_of(status):
    # Structured marker takes precedence over inherited legacy descriptions.
    for state in LABELS:
        if marker(state) in str(status):return state
    if 'Bản nháp V1J4' in str(status):return DRAFT
    if str(status).startswith(('V1J2 · chốt tự động','V1J3 · chốt tự động')):return OFFICIAL
    return None

def public_label(status):
    # Presentation only: revised editions stay unapproved in the owner UI.
    state=state_of(status)
    return LABELS[state] if state and state not in (OFFICIAL,REVISED) else ''

def classify(day,today,saved=None,private=False,revision=False):
    if revision:return REVISED if day<today or saved else DRAFT
    if saved:
        if saved.get('edition') or state_of(saved.get('status',''))==OFFICIAL:return OFFICIAL
        return (REBUILT if 'phục dựng' in saved.get('status','').casefold() else REVIEW) if day<today else DRAFT
    if private:return DRAFT
    if day<today:return REBUILT
    return DRAFT

def owner_enabled(local):return local is not None and os.environ.get('MIN_MN_OWNER_EDIT')=='true'

def edition_dirs(root,day):
    if root is None:return []
    p=Path(root)/'manual_editions_v1j7'/str(day)
    return sorted((x for x in p.glob('[0-9][0-9][0-9]') if x.is_dir()),reverse=True)

def load_editions(root,day,now):
    from morning_note_archive_v1b import load
    from morning_note_v1 import read_json
    from morning_note_twostage_v1j2 import at
    result=[]
    for p in edition_dirs(root,day):
        doc=read_json(p/f'{day}.json'); meta=doc.get('v1j7',{})
        try:
            if meta['version']!=int(p.name) or meta['owner_confirmed'] is not True or at(meta['approved_at'])!=at(doc['created_at']) or at(meta['approved_at'])>now:continue
            row=load(p,day,now)
            if row is not None:result.append({**row,'edition':meta})
        except (ValueError,TypeError,KeyError):continue
    return result

def manual_errors(day,cutoff,quotes,session,facts,groups,now,*,morning_payload=None,approved_base=None):
    from morning_note_twostage_v1j2 import market_errors,expected_us,cutoff as scheduled,INTL,final_errors,at
    from morning_note_v1 import num
    from morning_note_editor_v1h import display_groups
    from stock_news_v3184 import date_value,canonical_url
    from market_calendar import calendar_verified,is_trading_day
    errors=[]
    if not calendar_verified(day) or not is_trading_day(day):errors.append('Lịch giao dịch chưa xác minh hoặc ngày nghỉ')
    if now<scheduled(day) or cutoff<scheduled(day) or cutoff>now or cutoff.date()!=day:errors.append('Chưa đủ mốc chốt dữ liệu')
    try:errors.extend(market_errors(dict(session=str(session),quotes=quotes,facts=facts),day))
    except (ValueError,TypeError):errors.append('Chưa xác minh phiên EOD')
    # An opinion-only revision can reuse a previously finalized market/news snapshot.
    same_approved=bool(approved_base and classify(day,now.date(),approved_base)==OFFICIAL and approved_base.get('cutoff')==cutoff and approved_base.get('quotes')==quotes and approved_base.get('session')==session and approved_base.get('facts')==facts and approved_base.get('groups')==groups)
    if (day==now.date() or morning_payload is not None) and not same_approved:
        if not morning_payload:errors.append('Chưa có lượt cập nhật quốc tế buổi sáng hợp lệ')
        else:
            # Explicit owner confirmation replaces distribution switch, not market/time gates.
            p={**morning_payload,'session':str(session),'quotes':quotes,'facts':facts,'groups':groups,'distribution_confirmed':True}
            errors.extend(final_errors(p,day,asof=cutoff))
    elif not same_approved:
        # Historical source snapshots lack intraday timing; require same-session data
        # plus explicit human confirmation at the UI, not synthetic close timestamps.
        for code in INTL:
            q=quotes.get(code,{})
            if q.get('day')!=str(expected_us(day)) or num(q.get('price')) is None or num(q['price'])<=0 or num(q.get('change')) is None or not q.get('source'):errors.append('Chưa xác minh phiên quốc tế: '+code)
    groups=display_groups(groups)
    for k in ('world','macro','company'):
        rows=groups.get(k,[])
        if not rows:errors.append('Thiếu tin '+k)
        for row in rows:
            stamp=date_value(row.get('published_at'))
            if stamp is None or stamp>cutoff or not canonical_url(row.get('url')) or not row.get('source'):errors.append('Tin thiếu nguồn/mốc công bố: '+str(row.get('title',''))[:80])
    from morning_note_watch_v1j8 import watched,watch_rows,matches
    try:
        watched(groups)
        for slot in groups.get('watch',[]):
            row=slot.get('story')
            if row is not None:
                stamp=date_value(row.get('published_at'))
                if stamp is None or stamp>cutoff or not canonical_url(row.get('url')) or not row.get('source') or not matches(row,slot['symbol']):errors.append('Tin theo dõi chưa xác minh: '+slot['symbol'])
    except (ValueError,KeyError,TypeError):errors.append('Danh sách theo dõi không hợp lệ')
    return list(dict.fromkeys(errors))

def approve(local,day,cutoff,quotes,session,facts,groups,now,opinion,research,health,*,confirmed=False,morning_payload=None,reconstructed=False,approved_base=None):
    from morning_note_archive_v1b import snapshot,save_once
    from morning_note_opinion_v1j6 import clean
    if not owner_enabled(local) or not confirmed:raise PermissionError('Cần xác nhận của quản trị local')
    problems=manual_errors(day,cutoff,quotes,session,facts,groups,now,morning_payload=morning_payload,approved_base=approved_base)
    if problems:raise ValueError('; '.join(problems))
    opinion=clean(opinion)
    existing=edition_dirs(local,day);version=max([int(x.name) for x in existing] or [0])+1
    if version>999:raise ValueError('Đã đạt giới hạn phiên bản')
    status=marker(OFFICIAL)+' · chốt thủ công '+now.isoformat()+(' · bản phục dựng lịch sử' if reconstructed else '')
    # V1J10J: only a newly approved edition stores the unified 31/12 public selection.
    from morning_note_unified_v1j10j import DEMO_DAY, project
    if day==DEMO_DAY:
        approved_view=project(groups,day,cutoff)
        if not approved_view['company']:raise ValueError('No eligible company research in approved issue')
        groups={**groups,'company':approved_view['company']}
    doc=snapshot(day,cutoff,quotes,session,facts,groups,status,now,research,health)
    doc['opinion']=opinion
    doc['v1j7']=dict(version=version,owner_confirmed=True,approved_at=now.isoformat(),reconstructed=bool(reconstructed),previous_edition=version-1 if version>1 else None)
    p=Path(local)/'manual_editions_v1j7'/str(day)/f'{version:03}'
    return save_once(p,doc)
