"""B26 read-only review. Independent issuer evidence is not an ICB correction.
Never changes canonical catalog, listing status, publication gates or scoring.
"""
import datetime as dt
import json
from pathlib import Path
from listing_transfer_20261228 import max_hose_count
from sector_icb_mapping_v33181b25 import key, lookup
from sector_universe_v33181 import symbol
from sector_mapping_audit_v33181b24 import coverage, write_csv

REVISION = 'V33181B26'
REVIEW_DATE = dt.date(2026, 12, 27)
REVIEW_DAYS = 30
ARCHIVE_DAYS = 7
FUND = ((1,'8000','Tài chính'),(2,'8700','Dịch vụ tài chính'),(3,'8980','Quỹ đầu tư'),(4,'8985','Quỹ đầu tư'))
WOOD = ((1,'1000','Nguyên vật liệu'),(2,'1700','Tài nguyên Cơ bản'),(3,'1730','Lâm nghiệp và Giấy'),(4,'1733','Lâm sản và Chế biến gỗ'))
SEAFOOD = ((1,'3000','Hàng Tiêu dùng'),(2,'3500','Thực phẩm và đồ uống'),(3,'3570','Sản xuất thực phẩm'),(4,'3573','Nuôi trồng nông & hải sản'))
# Human-reviewed public exchange evidence, not a live trading-status feed.
REVIEWS = {
 'VIF': dict(exchange='HNX',paths=(WOOD,FUND),issuer='Tổng công ty Lâm nghiệp Việt Nam - CTCP',
     exchange_industry='Nông nghiệp, Lâm nghiệp và Thủy sản',market_evidence='listed_on_hnx_profile',
     status_note='HNX profile displayed trading stopped at review; effective date not established',
     urls=['https://www.hnx.vn/vi-vn/cophieu-etfs/chi-tiet-chung-khoan-ny-vif.html','https://hnx.vn/vi-vn/chi-tiet-tin-60007402-0.html'],
     candidate=WOOD,reason='Exchange issuer profile and listing announcement support forestry and wood processing, not an investment fund.'),
 'VNH': dict(exchange='UPCOM',paths=(SEAFOOD,FUND),issuer='CTCP Đầu tư Việt Việt Nhật',
     exchange_industry='Công nghiệp',market_evidence='registered_on_upcom_profile',
     status_note='HNX profile displays warning and restricted trading; current effective status not independently established',
     urls=['https://cms.hnx.vn/vi-vn/cophieu-etfs/chi-tiet-chung-khoan-uc-vnh.html','https://datafeed.mobile.hnx.vn/vi-vn/m-tim-kiem-VNH.html'],
     candidate=None,reason='Exchange broad industry does not establish either conflicting ICB path; obtain current business/revenue breakdown or corrected provider record.'),
}

def conflict_review(rows, conflicts, day):
    by_symbol = {r['symbol']:r for r in rows}
    if set(conflicts) != {r['symbol'] for r in rows if r['mapping']=='icb_conflict'}:
        raise ValueError('B26 conflict audit mismatch')
    out=[]
    for s,paths in sorted(conflicts.items()):
        row=by_symbol[s]; ref=REVIEWS.get(s); rec=dict(symbol=s,exchange=row['exchange'],review_state='NEEDS_REVIEW',proposed_parent='',proposed_child='',reviewed_date='',issuer='',exchange_industry='',market_evidence='',status_note='',evidence_urls='',reason='No matching reviewed evidence',source_conflict_retained=True)
        if ref and 0 <= (day-REVIEW_DATE).days <= REVIEW_DAYS and row['exchange']==ref['exchange'] and {key(p) for p in paths}=={key(p) for p in ref['paths']} and len(paths)==len(ref['paths']):
            rec.update({k:ref[k] for k in ('issuer','exchange_industry','market_evidence','status_note','reason')})
            rec.update(reviewed_date=REVIEW_DATE.isoformat(),evidence_urls=' | '.join(ref['urls']),review_state='INSUFFICIENT_EVIDENCE')
            if ref['candidate']:
                match=lookup(ref['candidate'])
                if not match: raise ValueError('B26 candidate has no B25 crosswalk')
                rec.update(proposed_parent=match[0],proposed_child=match[1],review_state='SUPPORTED_MIN_CANDIDATE')
        out.append(rec)
    return out


def hose_archive(root, day, live):
    """Same-provider set comparison; no official listing proof or implied tradability."""
    folder=Path(root)/'hose_public_v3310'/'catalog'
    candidates=[]
    for p in folder.glob('*.json'):
        try: d=dt.date.fromisoformat(p.stem)
        except ValueError: continue
        if p.stem==d.isoformat() and d<=day: candidates.append((d,p))
    base=dict(status='NO_RECENT_ARCHIVE',archive_date=None,archive_count=None,live_count=len(live),matched_count=None,only_live_count=None,only_archive_count=None,exact_match=None,official_listing_verified=False,source='SSI iBoard (same-provider comparison)')
    if not candidates: return base,[]
    d,p=max(candidates);base['archive_date']=d.isoformat()
    if (day-d).days>ARCHIVE_DAYS: return base,[]
    try:
        x=json.loads(p.read_text(encoding='utf-8-sig'));stamp=dt.datetime.fromisoformat(x['retrieved']);stocks=x['stocks']
        if x['schema']!=1 or x['date']!=p.stem or x['market']!='HOSE' or x['source']!='SSI iBoard công khai' or x['complete'] is not False or stamp.utcoffset()!=dt.timedelta(hours=7) or stamp.date()!=d or not isinstance(stocks,dict) or not 200<=len(stocks)<=max_hose_count(p.stem) or any(symbol(s)!=s or not isinstance(v,dict) or v.get('listed') is not None for s,v in stocks.items()): raise ValueError('invalid archive')
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        base['status']='INVALID_ARCHIVE';return base,[]
    old=set(stocks);common=old&live
    base.update(status='COMPARED',archive_count=len(old),matched_count=len(common),only_live_count=len(live-old),only_archive_count=len(old-live),exact_match=old==live)
    details=[dict(symbol=s,in_live_catalog=s in live,in_ssi_archive=s in old,official_listing_status='not_verified',comparison='MATCH' if s in common else 'ONLY_LIVE' if s in live else 'ONLY_ARCHIVE') for s in sorted(old|live)]
    return base,details


def readiness(doc, report, root, directory=None):
    rows=doc['rows']; day=dt.date.fromisoformat(doc['observed_date']); cov=coverage(rows)
    conflicts=report['icb_diagnostic']['active_conflicts']; reviews=conflict_review(rows,conflicts,day)
    hose={r['symbol'] for r in rows if r['exchange']=='HOSE'}
    archived,details=hose_archive(root,day,hose)
    supported=sum(r['review_state']=='SUPPORTED_MIN_CANDIDATE' for r in reviews)
    result=dict(version=REVISION,observed_at=doc['observed_at'],scope='read_only_probe',canonical_mapped=cov['ALL']['min_mapped'],canonical_conflicts=len(conflicts),supported_min_candidates=supported,remaining_without_supported_candidate=len(conflicts)-supported,canonical_changes=0,
        hose_catalog_count=len(hose),hose_mapping_complete=bool(hose) and cov['HOSE']['min_mapped']==len(hose),hose_archive=archived,official_listing_status='not_verified_marketwide',issuer_evidence_reviews=sum(bool(r['evidence_urls']) for r in reviews),trading_eligibility='not_verified',publication_blocked_by_icb=bool(conflicts),publication_rights='requires_existing_explicit_approval',published=False,production_scoring_changed=False)
    if directory:
        p=Path(directory);p.mkdir(parents=True,exist_ok=True)
        write_csv(p/'conflict_resolution_review.csv',['symbol','exchange','review_state','proposed_parent','proposed_child','reviewed_date','issuer','exchange_industry','market_evidence','status_note','evidence_urls','reason','source_conflict_retained'],reviews)
        write_csv(p/'hose_catalog_reconciliation.csv',['symbol','in_live_catalog','in_ssi_archive','official_listing_status','comparison'],details)
        (p/'publication_readiness.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return result
