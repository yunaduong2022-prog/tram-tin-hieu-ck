"""Explicit author-only archive command; no writes from public Streamlit UI."""
from pathlib import Path
from datetime import date
import argparse
import research_data_v301 as R
from stock_onepage_v3060 import livestream_note,manual_notes
from stock_profile_ui_v3062 import sections

def archive(code,stamp,root=R.ROOT):
    code=R.symbol(code);stamp=date.fromisoformat(stamp)
    if stamp>date.today():raise ValueError('Future archive date')
    shared=livestream_note(code,root);note=sections(shared) if shared else manual_notes(code,root)
    if not (note['thesis'] or note['risks']):raise ValueError('No published author note')
    target=Path(root)/'stock_manual_history_v3064'/code/(stamp.isoformat()+'.md')
    target.parent.mkdir(parents=True,exist_ok=True)
    text='\n\n'.join('## '+h+'\n'+note[k] for h,k in [('Tổng quan doanh nghiệp','profile'),('Luận điểm đầu tư','thesis'),('Rủi ro','risks'),('Nguồn tham khảo','sources'),('Cập nhật','updated')] if note[k])+'\n'
    with target.open('x',encoding='utf-8') as f:f.write(text)
    return target
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('symbol');p.add_argument('--date',required=True);a=p.parse_args();print(archive(a.symbol,a.date))
