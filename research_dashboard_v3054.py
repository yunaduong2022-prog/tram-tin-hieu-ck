"""Offline audit HTML and candidate CSV. No client JS, no publication."""
import csv,html
from pathlib import Path
from collections import Counter

def export(out,rows,audit):
    out=Path(out)
    def e(x):return html.escape(str(x if x is not None else '—'))
    fields=['symbol','broker','report_date','target_vnd','quality','reason','url','report_id','status']
    with (out/'target_review.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for r in rows:
            for d in [r]+r.get('pdf_read',[]):
                if d.get('target_vnd') is None:continue
                vals={**r,**d,'status':'pending_review'}
                w.writerow({k:(' '+str(vals[k]) if str(vals.get(k,'')).startswith(('=','+','-','@','\t','\r')) else vals.get(k)) for k in fields})
    sources=''.join('<tr>'+''.join('<td>'+e(x)+'</td>' for x in (s.get('source'),s.get('discovered'),s.get('read'),s.get('pdf_read'),len(s.get('errors',[]))))+'</tr>' for s in audit.get('sources',[]))
    table=''.join('<tr>'+''.join('<td>'+e(x)+'</td>' for x in (r.get('symbol'),r.get('broker'),r.get('report_date'),r.get('target_vnd'),r.get('quality'),r.get('reason'),len(r.get('revisions',[])),r.get('url')) )+'</tr>' for r in sorted(rows,key=lambda r:(r['symbol'],r['broker'])))
    content=f'''<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>MIN Research Data Center</title><style>body{{background:#151922;color:#e4e9ef;font:15px system-ui;margin:24px}}h1,h2{{color:#75ceb8}}table{{border-collapse:collapse;width:100%;font-size:13px}}td,th{{border-bottom:1px solid #34404d;padding:9px;text-align:left;overflow-wrap:anywhere}}th{{background:#222c38}}p{{color:#b9c5d0}}.stats{{display:flex;gap:16px;flex-wrap:wrap}}.stats b{{padding:16px;border:1px solid #34404d;border-radius:8px}}.scroll{{overflow-x:auto}}</style><h1>MIN Chứng Khoán · Research Data Center V3.0.5.4</h1><p>{e(audit.get('run_at'))} · Dữ liệu ứng viên, chưa duyệt. Không sử dụng để xuất bản.</p><div class="stats"><b>{len(rows)} báo cáo riêng biệt</b><b>{len({r['symbol'] for r in rows})} mã</b><b>{sum(r.get('target_vnd') is not None for r in rows)} giá mục tiêu cấp báo cáo</b><b>AlphaStock: {e(audit.get('alpha',{}).get('status'))}</b></div><h2>Nguồn thu thập lần hiện tại</h2><table><tr><th>Nguồn</th><th>Phát hiện</th><th>Đọc</th><th>PDF đạt</th><th>Lỗi</th></tr>{sources}</table><h2>Kho ứng viên và hàng đợi kiểm chứng</h2><div class="scroll"><table><tr><th>Mã</th><th>CTCK</th><th>Ngày</th><th>Mục tiêu (đ)</th><th>Chất lượng</th><th>Lý do</th><th>Phiên bản</th><th>URL</th></tr>{table}</table></div><p>Chi tiết từng tài liệu PDF, đoạn trích, trang và lịch sử hash: archive.json. Giá mục tiêu cấp PDF: target_review.csv. Dashboard chỉ đọc, không duyệt hay ghi vào ứng dụng.</p></html>'''
    (out/'research_dashboard.html').write_text(content,encoding='utf-8')
