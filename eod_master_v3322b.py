"""Independent SSI/CafeF staging coordinator. No publishing, no source substitution."""
import argparse
import csv
import datetime as dt
import hashlib
import json
import math
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import ssi_eod_v3322 as ssi

URL = 'https://cafef.vn/du-lieu/Ajax/PageNew/DataHistory/PriceHistory.ashx'
PRICE_KEYS = ('GiaMoCua', 'GiaCaoNhat', 'GiaThapNhat', 'GiaDongCua')


def positive(value):
    if isinstance(value, bool):
        raise ValueError('BOOLEAN')
    x = float(value)
    if not math.isfinite(x) or x <= 0:
        raise ValueError('PRICE')
    return x


def quantity(value):
    if isinstance(value, bool):
        raise ValueError('BOOLEAN')
    x = float(value)
    if not math.isfinite(x) or x < 0 or x != int(x):
        raise ValueError('QUANTITY')
    return int(x)


def parse_cafef(payload, start, day):
    if not isinstance(payload, dict) or payload.get('Success') is False:
        raise ValueError('PROVIDER_STATUS')
    data = payload.get('Data')
    rows = data.get('Data') if isinstance(data, dict) else data
    if not isinstance(rows, list):
        raise ValueError('SCHEMA')
    result = {}
    for r in rows:
        if not isinstance(r, dict):
            raise ValueError('ROW_SCHEMA')
        raw_date = r['Ngay']
        d = None
        for fmt in ('%d/%m/%Y', '%Y-%m-%d'):
            try:
                d = dt.datetime.strptime(raw_date, fmt).date()
                break
            except (TypeError, ValueError):
                pass
        if d is None or not start <= d <= day or d.weekday() > 4 or d in result:
            raise ValueError('DATE_OR_DUPLICATE')
        matched = quantity(r['KhoiLuongKhopLenh'])
        deal = quantity(r['KLThoaThuan'])
        raw = ssi.bar([*(positive(r[k]) for k in PRICE_KEYS), matched])
        adjusted = positive(r['GiaDieuChinh'])
        result[d] = (raw, adjusted, deal)
    return result


def fetch_cafef(symbol, start, day):
    url = URL + '?' + urlencode(dict(Symbol=symbol, StartDate=start.strftime('%m/%d/%Y'),
                                       EndDate=day.strftime('%m/%d/%Y'), PageIndex=1, PageSize=30))
    req = Request(url, headers={'Accept': 'application/json', 'User-Agent': 'MIN-Research-Audit/1.0'})
    with urlopen(req, timeout=20) as response:
        raw = response.read(2_000_001)
    if len(raw) > 2_000_000:
        raise ValueError('SIZE')
    return parse_cafef(json.loads(raw), start, day), hashlib.sha256(raw).hexdigest()


def check_cafef(old, data, day, prior, bad=False):
    # Use actual raw OHLC only. Never derive adjusted OHLC from close ratios.
    # If raw and adjusted closes differ, do not mix price bases into a candidate.
    bars = {d: row[0] for d, row in data.items()}
    state = ssi.classify(old, bars, day, prior, bad)
    if state in ssi.GOOD and any(abs(r[0][3] - r[1]) > .011 for r in data.values()):
        return 'PRICE_BASIS_REVIEW_REQUIRED'
    return state


def write_csv(path, header, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)


def stage_cafef(repo, out, day, scope):
    import market_calendar as mc
    start = min(ssi.prior_for_symbol('HPG',day)+ssi.prior_for_symbol('PVS',day))
    old, bad, universe = ssi.read_baseline(repo / 'data/eod_prices.csv', start, day)
    symbols = list(ssi.CONTROLS) if scope == 'controls' else list(dict.fromkeys((*ssi.CONTROLS, *sorted(universe))))
    out.mkdir()
    states, evidence, candidates = [], [], []
    stop = ''; errors = 0
    for i, symbol in enumerate(symbols):
        if i == len(ssi.CONTROLS) and not stop and not ssi.expansion_allowed(states):
            stop = 'CONTROL_NOT_VERIFIED'
        if stop:
            states.append([symbol, 'NOT_ATTEMPTED', stop]); continue
        try:
            if ssi.transfer_pause(symbol,day):
                states.append([symbol,'CONFIRMED_TRANSFER_PAUSE','VNX_HNX_TRANSFER_20261228']); continue
            prior=ssi.prior_for_symbol(symbol,day)
            data, digest = fetch_cafef(symbol, min(prior), day)
            if any(not mc.is_trading_day(d) for d in data):
                raise ValueError('UNEXPECTED_SESSION')
            for d, (raw, adj, deal) in sorted(data.items()):
                evidence.append([symbol, d.isoformat(), *raw, adj, deal, raw[4]+deal, digest])
            baseline=ssi.exclude_transfer_pause(symbol,{d:r for d,r in old[symbol].items() if d>=min(prior)},lambda r:r[4])
            clean=ssi.exclude_transfer_pause(symbol,data,lambda r:r[0][4]+r[2])
            state = check_cafef(baseline, clean, day, prior, symbol in bad)
            detail = ''; errors = 0
            if state in ssi.GOOD:
                candidates.append([symbol, day.isoformat(), *data[day][0], 'CAFEF_RAW', 'MATCHED_FIELD', 'REVIEW_REQUIRED'])
        except HTTPError as exc:
            state = stop = 'HTTP_' + str(exc.code); detail = ''
        except (URLError, TimeoutError, OSError) as exc:
            state = stop = 'TRANSPORT_ERROR'; detail = type(exc).__name__
        except (ValueError, KeyError, TypeError, OverflowError) as exc:
            state = 'SOURCE_ERROR'; detail = type(exc).__name__; errors += 1
            if errors >= 3:
                stop = 'CONSECUTIVE_SOURCE_ERRORS'
        states.append([symbol, state, detail]); print(f'CAFEF {i+1}/{len(symbols)} {symbol} {state}', flush=True)
        # Rate-limit requests. No access retries after refusal.
        if not stop and i+1 < len(symbols):
            time.sleep(2)
    write_csv(out/'status.csv', ['symbol','status','detail'], states)
    write_csv(out/'evidence.csv', ['symbol','date','raw_open','raw_high','raw_low','raw_close','volume_matched','adjusted_close','volume_deal','volume_total','response_sha256'], evidence)
    write_csv(out/'candidates.csv', ['symbol','date','open','high','low','close','volume_source','source','volume_basis','release_status'], candidates)
    result = dict(source='CAFEF', target=day.isoformat(), selected=len(symbols), existing_universe=len(universe), counts=dict(Counter(r[1] for r in states)), blocked=stop, candidates=len(candidates), production_writes=0, release='NOT_APPROVED')
    (out/'summary.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    return 0 if all(r[1] in ssi.GOOD for r in states) else 1


def run(a):
    import market_calendar as mc
    if a.source in ('ssi','auto') and not a.ssi_permission:
        raise SystemExit('SSI_PERMISSION_REQUIRED')
    if a.source in ('cafef','auto') and not a.cafef_permission:
        raise SystemExit('CAFEF_PERMISSION_REQUIRED')
    now = dt.datetime.now(ssi.TZ); expected = mc.expected_session(now, cutoff=(16,0)).date()
    day = dt.date.fromisoformat(a.day) if a.day else expected
    if day > expected or not mc.calendar_verified(now) or not mc.calendar_verified(day) or not mc.is_trading_day(day):
        raise SystemExit('SESSION_OR_CALENDAR_NOT_VERIFIED')
    repo = Path(a.repo).resolve(); out = Path(a.out).resolve()
    if out == repo or repo in out.parents:
        raise SystemExit('OUTPUT_MUST_BE_OUTSIDE_REPO')
    out.mkdir(parents=True, exist_ok=False)
    results = {}
    if a.source in ('ssi','auto'):
        results['ssi'] = subprocess.run([sys.executable, str(Path(__file__).with_name('ssi_eod_v3322.py')), '--repo', str(repo), '--out', str(out/'ssi'), '--day', day.isoformat(), '--scope', a.scope, '--permission-confirmed'], check=False).returncode
    if a.source == 'cafef' or (a.source == 'auto' and results.get('ssi') != 0):
        results['cafef'] = stage_cafef(repo, out/'cafef', day, a.scope)
    # Sources remain separate. An unsuccessful SSI run is never silently marked success.
    summary = dict(target=day.isoformat(), source_mode=a.source, scope=a.scope, source_exit_codes=results, release='NOT_APPROVED', production_writes=0, notes=['Separate staging evidence only; no combined dataset or production publication.', 'Missing target is not proof of no trade.', 'Raw/adjusted basis and provider rights require verification.'])
    (out/'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(json.dumps(summary, indent=2), flush=True)
    return 0 if all(code == 0 for code in results.values()) else 1


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--repo', default='.')
    p.add_argument('--out', required=True)
    p.add_argument('--day', default='')
    p.add_argument('--scope', choices=['controls','existing'], default='controls')
    p.add_argument('--source', choices=['ssi','cafef','auto'], default='cafef')
    p.add_argument('--ssi-permission', action='store_true')
    p.add_argument('--cafef-permission', action='store_true')
    raise SystemExit(run(p.parse_args()))
