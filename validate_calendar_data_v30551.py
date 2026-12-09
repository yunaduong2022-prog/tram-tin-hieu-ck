"""Validate only generated JSON before the data-only commit, independent of changing market dates."""
from pathlib import Path
import json
from datetime import date
from research_collect_v3051 import universe
from corporate_events_v30551 import article_url
from research_data_v301 import source_url

def validate(root):
    root=Path(root);codes=universe(root);counts={}
    for folder in ('stock_events_auto','research_pending_index'):
        n=0
        for p in (root/folder).glob('*.json'):
            if p.stem not in codes or p.stat().st_size>256000:raise ValueError('invalid generated file '+str(p))
            r=json.loads(p.read_text(encoding='utf-8-sig'))
            if r['symbol']!=p.stem:raise ValueError('mismatched symbol '+str(p))
            if folder=='stock_events_auto':
                ids=set()
                for x in r['events']:
                    assert x['symbol']==p.stem and x['source']=='VSDC' and article_url(x['url']) and x['validation']=='official_schema' and x['verified_fields'] is True and x['reviewed'] is False
                    assert x['id'] not in ids and x['kind'] in ('record_date','dividend','meeting','rights') and x['status'] in ('confirmed','tentative')
                    ids.add(x['id']);assert date.fromisoformat(x['published'])<=date.fromisoformat(x['start'])<=date.fromisoformat(x['end']);date.fromisoformat(x['record_date'])
                for h in r['holds']:
                    assert h['symbol']==p.stem and article_url(h['url']);date.fromisoformat(h['published'])
                    if h.get('record_date'):date.fromisoformat(h['record_date'])
            else:
                for x in r['reports']:
                    assert set(x)=={'url','broker','title','date','quality'} and source_url(x['url']) and x['broker'] and x['title']
                    if x['date']:date.fromisoformat(x['date'])
            n+=1
        counts[folder]=n
    return counts
if __name__=='__main__':print(validate(Path('data')))
