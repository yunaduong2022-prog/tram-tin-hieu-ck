"""Dated company disclosures; not an FA input or auto-generated recommendation."""
from datetime import date
import research_data_v301 as R

def profile(code,root,asof):
    items=[]
    for r in R.rows(root,'stock_official_v3067/'+R.symbol(code)+'_profile.csv'):
        try: stamp=date.fromisoformat(R.clean(r.get('published')))
        except ValueError: continue
        url=R.source_url(r.get('url'));text=R.clean(r.get('text'));source=R.clean(r.get('source'))
        if stamp<=asof and url and text and source:
            items.append(dict(text=text,source=source,published=stamp.isoformat(),url=url))
    if not items:return None
    latest=max(r['published'] for r in items)
    matches=[r for r in items if r['published']==latest]
    return matches[0] if all(r==matches[0] for r in matches) else None
