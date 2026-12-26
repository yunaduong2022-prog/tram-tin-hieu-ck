import sys,json
from pathlib import Path
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]);sys.path.insert(0,str(root))
import financial_easy_read_v3318 as F
data,meta=F.load_csv_series()
coverage={k:len(v) for k,v in data.items()}
required=set(F.METRICS);missing=[k for k in required if coverage[k]<11 or (2026,3) not in data[k]]
report={'version':F.VERSION,'coverage':coverage,'missing':missing,'source':meta['source'],'source_sha256':meta['source_sha256'],'source_checks':meta['checks'],'period_end':meta['period_end']}
out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('ACTUAL_CSV_COVERAGE',coverage)
if missing:raise SystemExit('STOP: incomplete CSV series: '+str(missing))
print('PHR_F1A_ACTUAL_COVERAGE_SUCCESS')
