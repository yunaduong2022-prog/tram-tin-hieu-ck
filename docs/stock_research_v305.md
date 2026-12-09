# V3.0.5 — Broker research evidence (independent research release)

Base: rolled-back V3.0.2.2, not failed V3.0.3. Technical engine, FA scoring, chart, EOD and startup are unchanged. Research only, on existing tabs. No vendor calls at page load. Five initial dossiers, nine target records (VRE 3, FPT 2, SSI 2, MBB 1, HPG 1). Not exhaustive broker coverage. Source links are attached per item, not generic broker home pages.

## Source decisions
* VRE: Shinhan 26 Oct, Vietcap official page 7 Sep (not the 4 Sep date in the reference screenshot), NHSV report cover dated 29 Oct (aggregators may use November posting date). NHSV PDF text available, page image retrieval failed; verify against the original PDF before treating the release date as the public dissemination date. No verified BVSC report for 33,300 in this batch.
* FPT: DSC body specifies 55,180 VND, headline rounds to 55,200; body used, rating THEO DÕI. Vietcap 26 Nov 64,400.
* SSI: DSC 4 Dec public summary gives 24,600 but does not show a rating; leave blank. Vietcap 12 Nov 26,800.
* MBB: Vietcap 23 Nov 28,000; HPG: Vietcap 11 Sep 32,700. No claim that every newer report has been captured.

## Review workflow
Add/update data/stock_research/SYMBOL.json. Keep source, exact document/report date YYYY-MM-DD, HTTPS report URL, `reviewed: true` only after human/source review. Sections profile, thesis, risks, catalysts accept text; targets accept broker (canonical name), target_vnd (positive VND per share), rating (blank if absent), optional method and horizon. Keep old evidence; resolve conflicting same-date reports before marking reviewed. Record corporate actions and revise price basis manually before interpreting comparison. Do not enter unverified news as facts or predictions as actual results. No automatic scrape/AI publication in this release. For additional brokers use separate reviewed entries. Withdrawn/invalid targets must be removed or marked reviewed false in the curated file; no automatic detection. Missing reports not inferred. Review date/availability separately if report cover date differs from public release; this module is not a point-in-time backtest feed.

Target sample uses latest eligible report per canonical broker within 180 calendar days, only reports dated on/before current date. No median for single broker. Price gaps suppressed for missing, nonpositive, future, >7 calendar days old or earlier than report. Raw price gaps do not adjust for corporate actions; not forecast returns. Different report horizons can differ; median is descriptive only. Technical EOD prices unchanged.

## Deployment
Push isolated validation branch, review PR, require `MIN Research V3.0.5 / Broker research and regression validation` success. Protect main manually through GitHub branch rules/ruleset after workflow is available; do not bypass failed checks. Verify both research tabs on Cloud for VRE and FPT and missing data on an uncovered code. Sidebar remains V3.0.2.2 because base technical app unchanged; research header shows V3.0.5. Memory optimization and financial data expansion postponed.
