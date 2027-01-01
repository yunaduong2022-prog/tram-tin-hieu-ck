"""Unified company research layout. Never writes a stored issue or opinion."""
from datetime import date
from copy import deepcopy

VERSION = 'V1J10J'
START = date(2027, 1, 1)
DEMO_DAY = date(2026, 12, 31)
FLAG = 'mn_unified_company'
LIMIT = 7


def active(cutoff):
    return cutoff.date() >= START


def choose(pool, cutoff, *, seen=(), previous=()):
    """First 48 hours, then at most 7 days, no duplicates or quota fillers."""
    from morning_note_research_v1j10i import select_companies
    candidates = [deepcopy(r) for r in pool if isinstance(r, dict) and not r.get('missing') and not r.get('watch_reused')]
    first, audit = select_companies(candidates, cutoff, seen=seen, previous=previous, limit=LIMIT, hours=48)
    if len(first) < LIMIT:
        used = {r['symbol'].upper() for r in first}
        rest = [r for r in candidates if str(r.get('symbol', '')).upper() not in used]
        extra, more = select_companies(rest, cutoff, seen=list(seen)+first, previous=previous, limit=LIMIT-len(first), hours=168)
        first.extend(extra)
        audit.extend(more)
    return [{**r, FLAG: True} for r in first], audit


def project(groups, day, cutoff, *, previous=()):
    """Private 31/12 review uses its actual observed cutoff; future issues use the company pool.
    A copy is returned. Original watch slots, opinions, and archives are not edited.
    """
    if day < DEMO_DAY:
        return deepcopy(groups)
    if cutoff.tzinfo is None or cutoff.date() != day:
        raise ValueError('Unified layout requires the original issue cutoff')
    out = deepcopy(groups)
    pool = list(out.get('company', []))
    if day == DEMO_DAY:
        # Reuse only already stored, material reviewed cards for this draft.
        from morning_note_watch_v1j8 import slots
        for slot in slots(out):
            if isinstance(slot.get('story'), dict):
                pool.append({**slot['story'], 'symbol': slot['symbol']})
    selected, _ = choose(pool, cutoff, seen=list(out.get('world', []))+list(out.get('macro', [])), previous=previous)
    if day == DEMO_DAY:
        # Preserve the previously reviewed lead and the order of existing company cards.
        order = {}
        for i, r in enumerate(pool):
            order.setdefault(r.get('symbol'), i)
        selected.sort(key=lambda r: order.get(r.get('symbol'), 999))
    out['company'] = selected
    out['watch'] = []
    return out


def _compact_public(groups):
    """Remove the appended boilerplate research question from company cards only.
    Source fields, research scores, stored snapshots and MIN's opinion are untouched.
    """
    out=deepcopy(groups)
    def strip_note(r):
        if isinstance(r,dict) and isinstance(r.get('summary'),str):
            import re
            r['summary']=re.split(r'\s+Góc nhìn nghiên cứu:\s*',r['summary'],maxsplit=1,flags=re.I)[0].rstrip()
    for r in out.get('company',[]):strip_note(r)
    for slot in out.get('watch',[]):
        if isinstance(slot,dict):strip_note(slot.get('story'))
    return out


def public_for_export(groups, day):
    """New editions have no public watch slots. Older stored editions keep their layout.
    The 31/12 private preview is explicitly projected by the UI before calling the exporters.
    """
    from morning_note_editor_v1h import display_groups
    unified = day >= START or any(r.get(FLAG) for r in groups.get('company', []) if isinstance(r, dict))
    if unified:
        copy = {**groups, 'company': [{**r, FLAG: True} for r in groups.get('company', []) if isinstance(r, dict)], 'watch': []}
        return _compact_public(display_groups(copy, company_limit=LIMIT))
    return _compact_public(display_groups(groups))


def card_batches(rows):
    rest = rows[1:LIMIT]
    return [rest[i:i+3] for i in range(0, len(rest), 3)]
