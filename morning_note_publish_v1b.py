"""Scheduled, immutable, explicitly unreviewed Morning Note archive from repository EOD."""
from datetime import datetime,time
from pathlib import Path
import pandas as pd
import morning_note_v1 as m
from morning_note_news_v1b import fetch
from morning_note_archive_v1b import eligible,snapshot,save_once


def main():
    now=datetime.now(m.VN);day=now.date();cutoff=datetime.combine(day,time(7,30),m.VN)
    if day.weekday()>=5 or now<cutoff:
        print('Skip: outside weekday publication window');return
    root=m.ROOT/'data';dest=root/'min_morning_note'
    if (dest/(str(day)+'.json')).exists():print('Skip: archive exists');return
    raw=pd.read_csv(root/'eod_prices.csv',encoding='utf-8-sig',usecols=['Mã','Ngày','Giá đóng cửa'])
    quotes,session=m.indices(m.load_index_frame(None,raw=raw,root=root),day)
    from us_overnight_macro import _fetch_all
    rows,_=_fetch_all();quotes.update(m.international(rows,day))
    items,errors,ok,total=fetch()
    codes=set(raw['Mã'].astype(str).str.strip().str.upper())-{'VNINDEX','VN30','VN100','VNMIDCAP','VNSMALLCAP'}
    groups=m.stories(items,cutoff,codes)
    from morning_note_research_v1e import merge_verified,manual_notes
    from morning_note_research_v1g import collect
    reports,health=collect(day)
    groups=merge_verified(groups,reports,cutoff,codes,manual_notes(dest/'research_editorial.json',cutoff,codes))
    if not eligible(day,cutoff,quotes,session,groups,ok,total,now):
        raise SystemExit(f'Gate blocked: session={session}; RSS={ok}/{total}; groups={ {k:len(v) for k,v in groups.items()} }; quotes={list(quotes)}. Review data before publishing.')
    facts=m.market(session,quotes['VNINDEX']['price'],root)
    from morning_note_ai_v1c import rewrite_draft
    groups,editor_status=rewrite_draft(groups)
    from morning_note_editor_v1h import display_groups
    groups=display_groups(groups)
    if not eligible(day,cutoff,quotes,session,groups,ok,total,now):raise SystemExit('Gate blocked: insufficient complete stories after editorial checks.')
    status=f'RSS {ok}/{total} nguồn · {editor_status} · chốt tin 07:30 GMT+7'
    if any(x.get('source') in {r.get('source') for r in reports} for rows in groups.values() for x in rows):status+=' · có điểm tin nghiên cứu'
    print(save_once(dest,snapshot(day,cutoff,quotes,session,facts,groups,status,datetime.now(m.VN),reports,health)))

if __name__=='__main__':main()
