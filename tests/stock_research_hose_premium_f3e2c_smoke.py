"""Real Streamlit route with established synthetic archive and R2 fixtures."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from streamlit.testing.v1 import AppTest
from stock_research_hose_f3e2_smoke import SCRIPT as LEGACY
SCRIPT=LEGACY.replace('from test_stock_research_hose_f3e2 import parsed_rows','''from test_stock_research_hose_f3e2 import parsed_rows
import financial_dashboard_hose_v3318f3e2b as fin
from test_financial_dashboard_hose_f3e2b import result
fin.load=lambda st,code,asof: result(code, cash_bad=True) if code=='HPG' else None''').replace("    render(code,GROUPS,", "    slot=st.empty()\n    render(code,GROUPS,").replace("foundation=True,navigation=True,sector_strength=", "foundation=True,navigation=True,premium_summary_slot=slot,sector_strength=")
def run():
    a=AppTest.from_string(SCRIPT.replace('ROOT_PATH',repr(str(ROOT))),default_timeout=120).run()
    for code in ('HPG','FPT','MBB','PVS','HPG'):
        a.selectbox(key='symbol').set_value(code).run();assert not a.exception,(code,a.exception)
        html=[x.proto.body for x in a.get('html')]
        h=[x for x in html if '<section class="min-e2c-summary">' in x]
        if code=='PVS':assert not h
        else:
            assert len(h)==1 and h[0].count("class='min-e2c-card'")==8,(code,h)
            assert code+' · ' in h[0]
            if code=='HPG':
                assert 'Vietcap · R2 · Q3/2026' in h[0]
                for mode in ('Năm','TTM','Quý'):
                    a.radio(key='hose_f3e2b_fin_period_'+code).set_value(mode).run();assert not a.exception,(code,mode,a.exception)
                    hs=[x.proto.body for x in a.get('html')];assert sum('<section class="min-e2c-summary">' in x for x in hs)==1;assert any('Bức tranh tài chính — HPG' in x for x in hs)
            else:assert 'Chưa có bộ R2 đủ điều kiện' in h[0] and 'Vietcap · R2 · Q3/2026' not in h[0]
        print(code,'PASS',flush=True)
    # Same route and synthetic finance fixture, but on the effective transfer day.
    post=SCRIPT.replace('FIXTURE_DAY=date(2026,12,27)','FIXTURE_DAY=date(2026,12,28)')
    assert post!=SCRIPT
    a=AppTest.from_string(post.replace('ROOT_PATH',repr(str(ROOT))),default_timeout=120).run()
    a.selectbox(key='symbol').set_value('PVS').run();assert not a.exception, a.exception
    h=[x.proto.body for x in a.get('html') if '<section class="min-e2c-summary">' in x.proto.body]
    assert len(h)==1 and h[0].count("class='min-e2c-card'")==8 and 'PVS · ' in h[0]
    assert 'Chưa có bộ R2 đủ điều kiện' in h[0] and 'Vietcap · R2 · Q3/2026' not in h[0]
    print('PVS post-transfer premium without R2 PASS',flush=True)
    print('STOCK_RESEARCH_HOSE_PREMIUM_F3E2C_RUNTIME_SUCCESS')
if __name__=='__main__':run()
