# MIN Trading V3.1.0 — Research Foundation

Base: V3.0.6.8, merge 0456f20. This patch uses previous saved packages to reconstruct source; SHA-256 checks on the actual checkout are mandatory. No provider or R2 credentials are used.

- EOD D/W/M: summary before indicator controls/chart: existing quote/metrics, existing D/W/M conclusion and existing forecast, existing FA/TA panel. Forecast is not an entry signal. Technical details remain available. 1H and stale/unscored branches retain their original chart layout.
- Preserve five EOD indicator defaults, zoom, existing engine and scoring functions, dark/light theme, and one-page research. No added recommendation algorithm.
- Production foundation mode hides empty editorial/sector/target placeholders and empty event cards. Existing source/date caveats and data-quality warnings remain; old render callers retain backwards-compatible defaults.
- One foreign-flow card and one chart using the same selected date/window. If the current session is missing, display a separately dated prior snapshot; never fill missing observations with zero or sum incomplete windows. Upstream provider/R2 sync remains unverified; run audit_foreign_v3068.py on the real environment.
- RS level compares with 100 at the start of the displayed window; RS versus its MA20 is a separate relation. No trace formula changes.
- Annual CFO from existing source-qualified BDS FA data, TTM separately labelled. CFO negative with positive profit is a review cue, not a conclusion about solvency. No invented FCF.
- New numeric formatter used on new summary, RS-adjacent text, and foreign-flow presentation; existing legacy charts/tables outside scope unchanged. No claim of full-site locale conversion.
- Historical tests changed only where expectations deliberately change (function presentation hashes, conditional sections, Vietnamese decimal formatting). Engine/scoring calculation guards remain unchanged.

Deferred: sticky navigation, presets, move events below chart, approved structured editorial workflow, sector expansion, full mobile visual QA, full theme/locale rollout, and provider synchronization diagnosis. No new company facts or editorial claims are added in this patch.

Before merge: require V3.1.0 workflow SUCCESS and all required checks; AppTest covers summary and research render/rerun, not actual browser full-page visual acceptance. Verify KBC, IDC, FPT, MBB and 1H on deployed website; if error, revert PR rather than bypass tests.
