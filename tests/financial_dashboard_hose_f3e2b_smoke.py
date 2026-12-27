"""Real UI route with synthetic data; no R2/network credentials in CI."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from streamlit.testing.v1 import AppTest
from stock_research_hose_f3e2_smoke import SCRIPT as LEGACY
SCRIPT=LEGACY.replace("from test_stock_research_hose_f3e2 import parsed_rows", "from test_stock_research_hose_f3e2 import parsed_rows\nimport financial_dashboard_hose_v3318f3e2b as fin\nfrom test_financial_dashboard_hose_f3e2b import result\nfin.load=lambda st,code,asof: result(code, cash_bad=code=='HPG') if code in ('HPG','FPT','KBC') else None")

def run():
    a=AppTest.from_string(SCRIPT.replace('ROOT_PATH',repr(str(ROOT))),default_timeout=120).run()
    for code in ('HPG','FPT','KBC','MBB','PVS','HPG'):
        a.selectbox(key='symbol').set_value(code).run();assert not a.exception,(code,a.exception)
        key='hose_f3e2b_fin_period_'+code
        if code in ('HPG','FPT','KBC'):
            for mode in ('Quý','Năm','TTM'):
                a.radio(key=key).set_value(mode).run();assert not a.exception,(code,mode,a.exception)
                html=[x.proto.body for x in a.get('html')];assert any('Bức tranh tài chính — '+code in x for x in html);assert sum(x.count('id="min311-finance"') for x in html)==1
                assert any('R2 ·' in x.value and 'điểm qua kiểm tra nội bộ' in x.value for x in a.caption)
            assert not any(x.key=='min_f3e2_archive_period_'+code for x in a.radio)
        else:assert not any(x.key==key for x in a.radio)
        print(code,'PASS',flush=True)
    print('STOCK_RESEARCH_HOSE_FINANCE_F3E2B_RUNTIME_SUCCESS')
if __name__=='__main__':run()
