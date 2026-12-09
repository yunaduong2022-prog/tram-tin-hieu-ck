"""Local, explicit publication preparation. Never pushes or auto-approves."""
from pathlib import Path
from datetime import date
import argparse, json, hashlib
import research_data_v301 as R
from research_quality_v3053 import atomic_json
KEYS=('profile','thesis','risks','catalysts','targets')

def read_json(path):
    p=Path(path)
    if p.stat().st_size>100_000_000: raise ValueError('Input exceeds limit')
    return json.loads(p.read_text(encoding='utf-8-sig'))

def saved_notes(code,root=R.ROOT,asof=None):
    """Use original approved snapshot only for absent sections, not on explicit withdrawal."""
    code=R.symbol(code); root=Path(root)
    live=R.research_notes(code,root,asof)
    primary=root/'stock_research'/f'{code}.json'
    raw=read_json(primary) if primary.is_file() else {}
    withdrawn=set(raw.get('withdrawn_sections',[]))
    baseline=R.research_notes(code,root/'research_baseline_v3055',asof)
    recovered=[]
    for k in KEYS:
        if k in withdrawn:live[k]=[]
        elif not live[k] and baseline[k]:live[k]=baseline[k];recovered.append(k)
    return live,recovered

def documents(archive):
    return {(r['report_id'],d['sha256'],d['url']):(r,d) for r in archive for d in [r]+r.get('pdf_read',[]) if r.get('report_id') and d.get('sha256') and d.get('url')}

def eligible(d):
    return d.get('scoped') is True and d.get('quality') not in ('metadata_only','quarantined')

def prepare(archive,decisions,root=R.ROOT,asof=None):
    asof=asof or date.today(); root=Path(root); docs=documents(archive); out={}; seen=set()
    if not isinstance(decisions,list) or not decisions:raise ValueError('Provide explicit decisions')
    for a in decisions:
        if a.get('verified_original') is not True or a.get('publication_authorized') is not True or not str(a.get('reviewer','')).strip():raise ValueError('Human original verification and publication authorization required')
        key=tuple(a.get(k) for k in ('report_id','sha256','url'))
        if key not in docs:raise ValueError('Unknown source or hash')
        r,d=docs[key];code=R.symbol(r['symbol']);section=a.get('section')
        if section not in KEYS or not eligible(d) or not R.source_url(d['url']):raise ValueError('Ineligible source or section')
        stamp=date.fromisoformat(a['report_date'])
        if stamp>asof or (d.get('report_date') and stamp.isoformat()!=d['report_date']):raise ValueError('Report date mismatch')
        row=dict(source=r['broker']+' · báo cáo gốc đã đối chiếu',url=d['url'],date=stamp.isoformat(),reviewed=True,reviewer=str(a['reviewer'])[:100],reviewed_on=asof.isoformat(),report_id=r['report_id'],sha256=d['sha256'])
        if section=='targets':
            value=a.get('target_vnd')
            if type(value) is not int or value!=d.get('target_vnd') or not d.get('target_evidence'):raise ValueError('Target not supported')
            row.update(broker=r['broker'],target_vnd=value,rating=str(d.get('rating') or a.get('rating') or '')[:60])
        else:
            excerpt=a.get('evidence_excerpt');text=str(a.get('text','')).strip()
            if not excerpt or not any(e.get('excerpt')==excerpt and not e.get('truncated') for e in d.get('evidence',[])):raise ValueError('Exact non-truncated source evidence required')
            if not text or len(text)>1000:raise ValueError('Require concise human-reviewed summary')
            row.update(text=text,evidence_sha256=hashlib.sha256(excerpt.encode()).hexdigest())
        if code not in out:
            p=root/'stock_research'/f'{code}.json'; base=root/'research_baseline_v3055'/'stock_research'/f'{code}.json'
            out[code]=read_json(p) if p.is_file() else read_json(base) if base.is_file() else {'symbol':code}
            if out[code].get('symbol')!=code:raise ValueError('Existing symbol mismatch')
        dest=out[code];items=dest.setdefault(section,[])
        if not isinstance(items,list):raise ValueError('Existing section malformed')
        if section in dest.get('withdrawn_sections',[]):raise ValueError('Section explicitly withdrawn')
        if section=='targets':
            same=[x for x in items if x.get('reviewed') is True and str(x.get('broker','')).casefold()==row['broker'].casefold() and x.get('date')==row['date']]
            if any(R.number(x.get('target_vnd'))!=value for x in same):raise ValueError('Existing approved target conflicts; resolve manually')
            if same:continue
        signature=(code,section,row.get('text'),row.get('broker'),row.get('target_vnd'),row['date'],row['url'])
        if signature in seen or any(all(x.get(k)==row.get(k) for k in ('text','broker','target_vnd','date','url')) for x in items):continue
        seen.add(signature);items.append(row)
    return out

def export(archive,decisions,root,out,asof=None):
    out=Path(out)
    if out.exists() or 'stock_research' in out.resolve().parts:raise ValueError('Choose a new staging directory outside live data')
    staged=prepare(archive,decisions,root,asof)
    for code,record in staged.items():
        if len(json.dumps(record,ensure_ascii=False).encode())>256000:raise ValueError('Per-symbol size limit')
    out.mkdir(parents=True,exist_ok=False)
    for code,record in staged.items():atomic_json(out/(code+'.json'),record)
    return staged

def render_center(code,notes,recovered=()):
    import streamlit as st
    with st.expander('Research Data Center · trạng thái hồ sơ',expanded=not bool(notes['thesis'])):
        c=st.columns(3)
        for col,label,key in zip(c,('Luận điểm đã duyệt','Rủi ro đã duyệt','Giá mục tiêu đã duyệt'),('thesis','risks','targets')):col.metric(label,len(notes[key]))
        if recovered:st.warning('Đang dùng bản sao nội dung đã duyệt trước đây cho mục thiếu: '+', '.join(recovered)+'.')
        st.caption('Chỉ đọc mã đang xem. Dữ liệu collector chưa duyệt không thay thế hồ sơ. Duyệt và xuất bản qua bản staging và Pull Request của quản trị viên.')
        st.link_button('Kho báo cáo chờ kiểm chứng (GitHub Actions)','https://github.com/yunaduong2022-prog/tram-tin-hieu-ck/actions/workflows/min_research_collect_v3051.yml')
        st.link_button('Tra cứu MBS','https://www.mbs.com.vn/bao-cao-phan-tich-co-phieu/')
        st.link_button('Tra cứu BSC','https://www.bsc.com.vn/trung-tam-bao-cao-phan-tich/')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--archive',required=True);p.add_argument('--decisions',required=True);p.add_argument('--root',type=Path,default=R.ROOT);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    print('Staged, NOT published:',', '.join(export(read_json(a.archive),read_json(a.decisions),a.root,a.out)))
