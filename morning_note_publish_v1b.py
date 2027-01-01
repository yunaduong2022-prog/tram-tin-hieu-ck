"""Scheduled, immutable, explicitly unreviewed Morning Note archive from repository EOD."""
from datetime import datetime,time,timedelta
from pathlib import Path
import os
import sys
import pandas as pd
import morning_note_v1 as m
from morning_note_news_v1b import fetch
from morning_note_archive_v1b import snapshot,save_once,load
from morning_note_v1i import previous_stories,fresh_rows,filter_groups,with_foreign,with_liquidity,gate,backup_r2


def main():
    if '--backup' not in sys.argv:
        raise SystemExit('V1J2: use morning_note_twostage_v1j2 --stage evening|morning|final')
    from morning_note_twostage_v1j2 import cutoff as scheduled_cutoff
    now=datetime.now(m.VN);day=now.date();cutoff=scheduled_cutoff(day)
    if '--backup' in sys.argv:
        path=m.ROOT/'data'/'min_morning_note'/f'{day}.json'
        if path.is_file():print('R2:',backup_r2(path))
        return
    if day.weekday()>=5 or not cutoff<=now<=cutoff+timedelta(minutes=45):
        print('Skip: outside weekday draft window');return
    root=m.ROOT/'data';dest=root/'min_morning_note'; path=dest/(str(day)+'.json')
    if path.exists():
        if load(dest,day,cutoff) is None:raise SystemExit('Existing archive invalid; do not overwrite')
        print('Existing immutable archive; no refresh');return
    raw=pd.read_csv(root/'eod_prices.csv',encoding='utf-8-sig',usecols=['Mã','Ngày','Giá đóng cửa'])
    quotes,session=m.indices(m.load_index_frame(None,raw=raw,root=root),day)
    from us_overnight_macro import _fetch_all
    rows,_=_fetch_all();quotes.update(m.international(rows,day))
    items,errors,ok,total=fetch()
    codes=set(raw['Mã'].astype(str).str.strip().str.upper())-{'VNINDEX','VN30','VN100','VNMIDCAP','VNSMALLCAP'}
    previous=previous_stories((dest,),day,cutoff)
    groups=m.stories(fresh_rows(items,cutoff,previous,raw=True),cutoff,codes,limit=16)
    from morning_note_research_v1e import merge_verified,manual_notes
    from morning_note_research_v1g import collect
    reports,health=collect(day)
    groups=merge_verified(groups,reports,cutoff,codes,manual_notes(dest/'research_editorial.json',cutoff,codes),editorial_v1j=True,previous=previous)
    # Preserve exact numeric evidence. No LLM-generated statements in unattended drafts.
    groups=filter_groups(groups,cutoff,previous)
    close=quotes.get('VNINDEX',{}).get('price')
    facts=with_liquidity(m.market(session,close,root),session,close,allow_fetch=True)
    facts=with_foreign(facts,session,root,allow_fetch=True,close=close)
    finished=datetime.now(m.VN)
    problems=gate(day,cutoff,quotes,session,facts,groups,ok,total,finished)
    if problems:raise SystemExit('Gate blocked: '+'; '.join(problems))
    status=f'RSS {ok}/{total} nguồn · bản nháp tự động chưa duyệt · tin trước {cutoff:%H:%M} · giá ngày lấy lúc {finished:%H:%M} GMT+7'
    # Keep only research metadata, not extracted third-party full document/segments.
    refs=[{k:r[k] for k in ('source','title','url','report_date','published_at','listing_published_at','document_type','content_state') if k in r} for r in reports]
    doc=snapshot(day,cutoff,quotes,session,facts,groups,status,finished,refs,health)
    from morning_note_export_v1b import export
    png,pdf=export(day,quotes,session,facts,groups,status)
    out=Path(os.environ.get('MIN_MN_EXPORT_DIR','morning_note_output'));out.mkdir(parents=True,exist_ok=True)
    (out/f'MIN_Morning_Note_{day}.png').write_bytes(png);(out/f'MIN_Morning_Note_{day}.pdf').write_bytes(pdf)
    print(save_once(dest,doc))

if __name__=='__main__':main()
