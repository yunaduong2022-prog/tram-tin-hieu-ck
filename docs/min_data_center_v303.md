# MIN Trading V3.0.3 — Data Center & Memory Optimization

## Scope
- Preallocate D/W/M result arrays using the existing full-history engine and exactly the existing retention (D=750, W=260, M=all). Mixed schema/dtypes use the old assembler. No new signal or FA formula.
- EOD: single in-process bundle owner, serialized cold preparation across sessions, cache invalidation tied to file signatures, no additional Streamlit cached frame/raw serialization or on-request pickle write. The legacy offline warmup is still available locally via `python startup_accel.py`; cache is private and machine/version specific. A new Cloud process still computes D/W/M once if no valid local cache exists. No transfer of pickles via R2/GitHub.
- Existing technical chart workspace and engine files remain untouched. Non-EOD path uses the same optimized assembler with fallback.
- Sidebar: open Data Center and opt in to an EOD audit and financial coverage. Audit shows freshness separately from logged failures, duplicate cleaned EOD rows, source-qualified listing hints when same-day audit is present. Downloads are read-only. Retry review list is not an automatic collector. Actual SSI Windows collector/log is not in the reconstructed source; do not substitute another provider or bypass price checks.
- `python financial_catalog_v303.py --out <new-empty-folder-outside-repo> --asof YYYY-MM-DD` exports existing source-qualified records per stock. Source units/periods remain distinct. No synthetic absolute quarters, no new data acquisition. Existing reviewed VRE quarters retained. No full BCTC 2020–2026 archive located in available sources.

## Baseline snapshot (2026-12-08, reconstructed source ZIP + 3.0.1–3.0.2.2 patches)
496 symbols including index; 788895 rows; 414 latest-session symbols; 82 older. 50 listed failures (metadata may truncate list): 27 target missing, 12 price basis mismatch, 6 empty StockInfo/chart length mismatch, 3 insufficient overlap, 2 no overlap. 33 in review queue. 0 duplicate cleaned symbol/day rows. 495 non-index symbols have directory names; 137 have at least one block of financial metrics in the existing research adapter; 116 have growth series; one has reviewed absolute quarterly data (VRE, 6 quarters). This is not coverage of all FA scoring modules.

Separate Linux processes, pandas 2.2.3, same full dataset and retention: peak RSS of D/W/M benchmark 687.3 MiB old vs 437.5 MiB new; D/W/M duration 39.92s vs 38.01s; identical output memory_usage(deep=True) 157.5 MiB. Peak includes data reading. Not a cloud RSS prediction. Measured 50-symbol frame equality, market/screener/Wyckoff fingerprints; full-universe parity required in CI. Tests on Windows and actual deployed Streamlit not yet run.

## Deployment
Run the installer; it backs up modified source, uses a separate worktree and validates exact source hashes before changes. Merge only when `MIN Data Center V3.0.3 / Memory and data parity validation` succeeds and all required checks pass. No production deploy or remote modification by package generation.

## Acceptance
Cold app restart with same EOD data, single active session: record sidebar RSS, readiness RSS; switch between market, research, screener, charts, and backtest; check multiple sessions; check VRE FA/TA, D/W/M, chart signals and existing EOD coverage; open audit and download CSV. Record repeated RSS measurements under same workload; 800 MiB remains a goal, not a promise. Do not delete history or change price-basis guards to meet memory goals.
