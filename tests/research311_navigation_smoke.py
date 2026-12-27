import sys
from pathlib import Path
from html.parser import HTMLParser
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

class GradientHeading(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.active=False; self.bold=False; self.parts=[]; self.current=[]
    def handle_starttag(self,tag,attrs):
        if tag=='div' and 'min-f1b-head' in dict(attrs).get('class','').split():
            self.active=True
        if self.active and tag=='b': self.bold=True; self.current=[]
    def handle_data(self,data):
        if self.bold: self.current.append(data)
    def handle_endtag(self,tag):
        if self.bold and tag=='b':
            self.parts.append(''.join(self.current)); self.bold=False
        if tag=='div': self.active=False

def check_idc(a, active):
    assert not any(re.match(r"^\d{2} · ",h.value) for h in a.subheader), ("IDC","duplicate legacy heading")
    html=[h.proto.body for h in a.get('html')]
    headings=[]
    for body in html:
        parser=GradientHeading();parser.feed(body)
        if parser.parts:
            assert len(parser.parts)==2, ('invalid gradient heading', parser.parts)
            number,label=parser.parts
            if re.fullmatch(r'\d{2}',number): headings.append((number,label))
    expected=[('01','Hoạt động kinh doanh & tổng quan doanh nghiệp'),
              ('02','Bức tranh tài chính — IDC' if active else 'Kết quả kinh doanh & sức khỏe tài chính'),
              ('03','Định giá & so sánh cùng ngành'),('04','Dòng tiền'),
              ('05','Góc nhìn công ty chứng khoán'),('07','Rủi ro cần theo dõi')]
    assert headings==expected, ('IDC', 'wrong gradient sections or order',headings)
    positions=[]
    for key in ('overview','finance','valuation','flow','broker','thesis'):
        marker='id="min311-'+key+'"'
        assert sum(body.count(marker) for body in html)==1, ('IDC', 'missing or duplicate anchor',key)
        positions.append(next(i for i,body in enumerate(html) if marker in body))
    assert positions==sorted(set(positions)), ('IDC','wrong anchor order',positions)
    markdown=[m.value for m in a.markdown]
    assert '**Luận điểm đầu tư**' in markdown, ('IDC','missing thesis')
    assert any('Dữ kiện & yếu tố cần theo dõi' in m for m in markdown), ('IDC','missing automatic research')
    assert markdown.count('FLOW_CALLBACK')==1, ('IDC','missing or duplicate flow callback')
    assert markdown.count('EVENTS_CALLBACK')==1, ('IDC','missing or duplicate events callback')
    captions=[c.value for c in a.caption]
    period=[r for r in a.radio if r.label=='Kỳ biểu đồ tài chính']
    assert len(period)==int(active), ('IDC','wrong financial mode')
    if active:
        assert any('272 điểm qua kiểm tra nội bộ' in c and '2026-Q2' in c and 'không cộng Năm/TTM' in c for c in captions), ('IDC','missing quality caution')
        assert len(a.get('plotly_chart'))>=8, ('IDC','missing charts')

def check(a, code, active=False):
    assert not a.exception, (code, a.exception)
    assert not a.tabs, (code, 'unexpected tabs')
    captions = [c.value for c in a.caption]
    assert any('MIN CHỨNG KHOÁN · NGHIÊN CỨU CỔ PHIẾU V3.1.4.1' == c for c in captions), (code, 'wrong version', captions)
    assert not any('Chưa có nhận định được cập nhật' in c for c in captions), (code, 'empty editorial')
    assert not any('Chưa có thông tin mô hình kinh doanh' in c for c in captions), (code, 'empty profile')
    if code=='IDC':
        check_idc(a,active)
        return
    headings = [h.value for h in a.subheader]
    numbered = [h for h in headings if re.match(r'^\d{2} · ', h)]
    labels = [h.split(' · ', 1)[1] for h in numbered]
    expected = ['Tổng quan doanh nghiệp', 'Kết quả kinh doanh & sức khỏe tài chính']
    if 'Luận điểm đầu tư' in labels:
        expected.append('Luận điểm đầu tư')
    expected += ['Định giá & so sánh cùng ngành', 'Dòng tiền']
    assert labels == expected, (code, 'wrong sections or order', numbered)
    assert numbered == [f'{i:02d} · {label}' for i, label in enumerate(expected, 1)], (code, 'wrong numbering', numbered)
    markdown = [m.value for m in a.markdown]
    assert 'FLOW_CALLBACK' in markdown, (code, 'missing flow callback')
    if code in ('IDC', 'KBC'):
        assert 'Luận điểm đầu tư' in labels, (code, 'missing research section')
        assert any('Dữ kiện & yếu tố cần theo dõi' in m for m in markdown), (code, 'missing automatic research')
    if code == 'KBC':
        assert any('Dòng tiền kinh doanh theo năm' in m for m in markdown), (code, 'missing CFO history')
import re

def run():
    from streamlit.testing.v1 import AppTest
    for code,active in [(c,False) for c in ('IDC','KBC','FPT','HPG','MBB','SSI')]+[('IDC',True)]:
        a=AppTest.from_string(f'''from stock_onepage_v3060 import render
from watchlist import GROUPS
import research_context_v30551
from datetime import date
research_context_v30551.today=lambda:date(2026,12,11)
import streamlit as st
import stock_onepage_v3060 as page
import financial_dashboard_general_v3318f3e1 as general
import stock_research_hose_v3318f3e2 as hose_scope
from unittest.mock import patch
# Synthetic note fixture: production notes can be private or absent in CI.
page.livestream_note=lambda code,root: '## Luận điểm đầu tư\\nNội dung kiểm thử bố cục.' if code=='IDC' else ''
page.manual_notes=lambda code,root: dict(thesis='',risks='',sources='',updated='',profile='')
result=None
if {active!r}:
    from test_financial_dashboard_general_f3e1 import fixture,aud
    rows=fixture()
    next(v for n,p,d,v in rows if n=='Cash Flow.csv' and p=='2026-Q2')['cfa37']='10'
    data,meta=aud(rows);meta['release']=general.APPROVED_RELEASE
    result=(data,meta)
# Explicit offline fixture, no R2 access or credentials in CI. Real renderer is not mocked.
with patch.object(general,'load',return_value=result), patch.object(hose_scope,'eligible',return_value=False):
    render({code!r},GROUPS,{{'P/E':'8,34','P/B':'2,09'}},None,None,'Định giá tham khảo',flow=lambda:st.markdown('FLOW_CALLBACK'),events=lambda:st.markdown('EVENTS_CALLBACK'),foundation=True,navigation=True)''',default_timeout=120).run()
        check(a,code,active)
        a.run();check(a,code,active)
        if active:
            for mode in ('Năm','TTM','Quý'):
                a.radio(key='idc_f3e1_fin_period').set_value(mode).run()
                check(a,code,active)
        print(code,'R2 fixture' if active else 'legacy data path','PASS',flush=True)

if __name__=='__main__':run()
