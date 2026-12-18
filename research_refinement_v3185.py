"""Research display helpers: no trading engine or provider credentials."""
from datetime import date,datetime
from html import escape
import math,re


def broker_gap_html(html,price,day):
    try:
        price=float(price); d=date.fromisoformat(str(day)[:10])
        if not math.isfinite(price) or price<=0 or d<date(2026,12,16):raise ValueError()
    except (ValueError,TypeError,OverflowError):price=None;d=None
    def row(m):
        cells=list(re.finditer(r'<td(?:\s[^>]*)?>(.*?)</td>',m[0],re.S))
        if len(cells)!=7:return m[0]
        target=cells[2][1].strip().replace('.','')
        if not target.isdigit() or price is None:txt='—';cls=''
        else:
            gap=(int(target)/price-1)*100
            txt=f'{gap:+.1f}%'.replace('.',',');cls=' class="green"' if gap>0 else ' class="red"' if gap<0 else ''
        c=cells[3];return m[0][:c.start()]+f'<td{cls}>{txt}</td>'+m[0][c.end():]
    # Only the target comparison column, never source recommendations/forecasts.
    html=re.sub(r'<tr><td>.*?</tr>',row,html,flags=re.S)
    label='Giá EOD '+f'{price:,.0f}'.replace(',','.')+' đồng ngày '+d.strftime('%d/%m/%Y') if price is not None else 'Chưa có giá EOD phù hợp; không tính chênh lệch'
    return html.replace('Tự tính từ giá 27.600 đồng ngày 16/12.',label+'.')


def missing_flow_dates(model):
    return [d.strftime('%d/%m/%Y') for d,r in zip(model.get('dates',[]),model.get('rows',[])) if r is None]


def news_heading(dark):
    bg='linear-gradient(105deg,#20594F,#19252F)' if dark else 'linear-gradient(105deg,#153574,#086D7A 52%,#008447)'
    return f'<div class="min3185-news-title" style="background:{bg};color:#fff;padding:10px 12px;border-radius:6px;font-weight:700;font-size:16px">06 · Tin tức &amp; sự kiện</div>'


def kpi_definition(label):
    return {'P/E TTM':'Giá / EPS 12 tháng','P/B':'Giá / giá trị sổ sách mỗi CP','ROE TTM':'Tỷ suất sinh lời trên vốn chủ sở hữu','ROA TTM':'Tỷ suất sinh lời trên tổng tài sản','EPS TTM':'Thu nhập mỗi CP trong 12 tháng gần nhất','BVPS':'Giá trị sổ sách mỗi CP'}.get(label,'')
