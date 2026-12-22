"""Read-only research commentary for the dated PHR pilot; no scoring or data mutations."""
from html import escape, unescape
import re
import math

CSS = '''<style>
.phr-research .v3199-drivers{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:10px 0}
.phr-research .v3199-driver{background:var(--phr-panel);border:1px solid var(--phr-line);border-radius:8px;padding:12px;min-width:0;line-height:1.55}
.phr-research .v3199-driver h3{color:var(--phr-text);margin:4px 0 8px;font-size:15px}
.phr-research .v3199-driver p{margin:5px 0;font-size:13px}
.phr-research .v3199-driver .v3199-kind{color:var(--phr-blue);font-size:11px;font-weight:650}
.phr-research .v3199-driver .v3199-watch{color:var(--phr-gold)}
.phr-research .v3199-insight{margin:10px 0 0;padding:9px 11px;border-left:3px solid var(--phr-accent,var(--phr-green));background:var(--phr-panel);border-radius:4px;line-height:1.55}
.phr-research .v3199-insight p{margin:4px 0}
.phr-research .mini,.phr-research .foot,.phr-research .desc{opacity:1;color:var(--phr-muted,inherit)}
.phr-research .v3199-earnings-grid{grid-template-columns:repeat(4,minmax(0,1fr))!important}
.phr-research section[id]{scroll-margin-top:110px}
@media(max-width:900px){.phr-research .v3199-earnings-grid{grid-template-columns:repeat(2,minmax(0,1fr))!important}}
@media(max-width:650px){.phr-research .v3199-drivers,.phr-research .v3199-earnings-grid{grid-template-columns:1fr!important}}
.phr-research .v3199-drivers{align-items:stretch;gap:12px}
.phr-research .v3199-driver{padding:14px;line-height:1.5;display:flex;flex-direction:column}
.phr-research .v3199-driver h3{margin:4px 0 6px;font-size:16px}
.phr-research .v3200-driver-metric{display:block;font-size:22px;line-height:1.25;color:var(--phr-text);margin:2px 0 4px;overflow-wrap:anywhere}
.phr-research .v3200-caveat{color:var(--phr-gold);font-size:12px!important;margin:0 0 8px!important}
.phr-research .v3201-driver-body{border-top:1px solid var(--phr-line);padding-top:6px}
.phr-research .v3201-driver-row{padding:6px 0;border-bottom:1px solid var(--phr-line)}
.phr-research .v3201-driver-row:last-child{border-bottom:0;padding-bottom:0}
.phr-research .v3201-driver-row>b{color:var(--phr-blue);font-size:12px;display:block}
.phr-research .v3201-driver-row:last-child>b{color:var(--phr-gold)}
.phr-research .v3201-driver-row>p{margin:2px 0 0;font-size:13px;line-height:1.55}
@media(max-width:650px){.phr-research .v3199-driver{padding:12px}}
</style>'''
VALUATION_CSS='''<style>.vi3175.min3179-valuation .vi3175-kpi:nth-child(n+5){padding:5px 9px!important;min-height:0!important}.vi3175.min3179-valuation .vi3175-kpi:nth-child(n+5) b{font-size:17px!important}.vi3175.min3179-valuation .v3188-annual-grid{align-items:start!important}</style>'''
FLOW_CSS='''<style>[class*="st-key-min3192_foreign_"] .min3187-flow-grid b{font-size:26px!important;line-height:1.25!important}</style>'''
NEWS_CSS='''<style>.st-key-min3185_news_PHR .v3199-news-impact{border-top:1px solid var(--line,#8994a044);margin-top:7px;padding-top:6px;font-size:12px;line-height:1.5}.st-key-min3185_news_PHR .v3199-news-impact b{color:var(--txt,inherit)}</style>'''
# Reusable data contract: populate only with researched company-specific entries.
# No PHR content is returned for any other symbol.
DRIVERS = (
('Chuyển đổi đất cao su','Thu nhập hữu hạn · 2026–2027 theo dự báo', 'VSIP III và Bắc Tân Uyên 1 là hai dự án theo dõi trong snapshot. Chuyển đổi đất giúp PHR có thể hiện thực hóa giá trị sử dụng đất thông qua bồi thường, hợp tác hoặc quyền lợi dự án.', 'Khoản bồi thường có thể đóng góp vào lợi nhuận và dòng tiền, nhưng thời điểm hạch toán không đồng nhất với thời điểm thực thu. Không ngoại suy khoản thu một lần thành lợi nhuận thường xuyên.', 'Hồ sơ bàn giao, thỏa thuận bồi thường và lịch thanh toán; dự báo 3.550 tỷ của FPTS không phải số phải thu đã xác minh.','Chậm pháp lý hoặc thanh toán có thể làm dịch chuyển lợi nhuận giữa các năm.'),
('Khu công nghiệp','Nguồn thu có thể kéo dài · phụ thuộc pháp lý', 'Tân Bình và Nam Tân Uyên là các khoản lợi ích hiện hữu; PHR có 32,85% vốn tại Nam Tân Uyên theo snapshot. Tân Lập 1 và Bắc Tân Uyên 2 là hướng phát triển mới. Quỹ đất công nghiệp có thể tạo giá trị qua khai thác và dịch vụ.', 'Tác động có thể là doanh thu cho thuê, dịch vụ hoặc phần lợi nhuận liên kết, tùy quyền lợi và phương thức hạch toán. Không cộng toàn bộ kết quả NTC vào PHR.', 'Theo dõi phê duyệt, đất thương phẩm, vốn, khách thuê, tiến độ bàn giao và tỷ lệ lấp đầy. Chưa có mốc lợi nhuận xác nhận cho dự án mới.','Chậm triển khai, chi phí đầu tư tăng hoặc nhu cầu thuê yếu.'),
('Phục hồi hoạt động cao su','Kinh doanh cốt lõi · phục hồi có điều kiện', 'Giá bán, sản lượng và năng suất ảnh hưởng trực tiếp đến doanh thu cao su; kiểm soát chi phí quyết định phần lợi nhuận giữ lại. Hoạt động này có tính lặp lại hơn khoản bồi thường.', 'Biên gộp toàn doanh nghiệp Q3/2026 là 15,31%; chi phí thuê đất tăng là yếu tố cần theo dõi theo FPTS. Chưa đủ cơ sở kết luận riêng biên cao su đã phục hồi.', 'Theo dõi giá bán, sản lượng, giá vốn, tiền thuê đất và biên lợi nhuận từng quý.','Giá cao su giảm hoặc chi phí tăng có thể làm lợi nhuận thường xuyên yếu đi.'),
('Năng lượng và nông nghiệp công nghệ cao','Kỳ vọng · chưa xác nhận đóng góp', 'Mở rộng lĩnh vực có thể đa dạng hóa nguồn thu và khai thác nguồn lực, giảm phụ thuộc vào khoản thu chuyển đổi đất khi các dự án thực sự vận hành.', 'Chỉ có thể đánh giá doanh thu, lợi nhuận và dòng tiền khi biết quy mô, vốn, công suất và hiệu quả dự án. Kỳ vọng từ 2027 của FPTS chưa phải kết quả thực tế.', 'Xác minh phê duyệt, nguồn vốn, tiến độ, thời điểm vận hành và hợp đồng đầu ra.','Rủi ro đầu tư lớn, chậm vận hành hoặc hiệu quả thấp hơn dự kiến.'),
)

def display_brand(s):
    """Rebrand rendered text only; no mutation of research sources or keys."""
    return s.replace('MIN TRADING','MIN CHỨNG KHOÁN').replace('MIN Trading','MIN Chứng Khoán').replace('Min Trading','Min Chứng Khoán')

# Short summaries are editorial paraphrases of DRIVERS, not new data.
DRIVER_SUMMARIES = (
    ('Động lực 2026–2027 · hữu hạn','3.550 tỷ dự báo','Bồi thường VSIP III và Bắc Tân Uyên 1 có thể tạo lợi nhuận và dòng tiền lớn, tùy tiến độ thực hiện.','Không phải số phải thu đã xác minh.'),
    ('Tiềm năng dài hạn · có điều kiện','32,85% vốn NTC','Khai thác đất công nghiệp, dịch vụ và lợi nhuận liên kết có thể tạo nguồn thu sau giai đoạn bồi thường.','Phụ thuộc pháp lý, khách thuê và quyền lợi dự án.'),
    ('Kinh doanh cốt lõi · có điều kiện','15,31% biên gộp Q3','Giá bán, sản lượng và kiểm soát chi phí quyết định khả năng phục hồi lợi nhuận thường xuyên.','Biên gộp toàn doanh nghiệp, không phải riêng cao su.'),
    ('Kỳ vọng mới · chưa xác nhận','Từ 2027 theo FPTS','Năng lượng và nông nghiệp công nghệ cao có thể đa dạng hóa nguồn thu nếu đi vào vận hành.','Chưa xác nhận quy mô đóng góp.'),
)

def growth_html(code):
    if str(code).strip().upper()!='PHR': return ''
    cards=[]
    for (name,kind,why,impact,condition,risk),(horizon,metric,brief,caveat) in zip(DRIVERS,DRIVER_SUMMARIES):
        detail=''.join('<div class="v3201-driver-row"><b>'+escape(k)+'</b><p>'+escape(v)+'</p></div>' for k,v in [('Vì sao tăng trưởng',why),('Tác động tài chính',impact),('Điều kiện & thời điểm',condition),('Rủi ro',risk)])
        cards.append('<div class="v3199-driver"><span class="v3199-kind">'+escape(horizon)+'</span><h3>'+escape(name)+'</h3><strong class="v3200-driver-metric">'+escape(metric)+'</strong><p class="v3200-caveat">'+escape(caveat)+'</p><div class="v3201-driver-body"><p class="v3199-kind">'+escape(kind)+'</p>'+detail+'</div></div>')
    return '<div class="v3199-growth"><h3>Phân tích chuyên sâu động lực tăng trưởng</h3><div class="v3199-drivers">'+''.join(cards)+'</div><p class="mini">Nhận định MIN Chứng Khoán dựa trên snapshot WiData 16/12/2026, metadata FPTS 14/12/2026, VDSC và Vietcap đã lưu trên trang. Chưa đối chiếu đầy đủ báo cáo gốc; các dự báo không phải kết quả đã xác nhận.</p></div>'


def append_section(s, marker, body):
    if marker not in s or not s.rstrip().endswith('</section>'): return s
    i=s.rfind('</section>');return s[:i]+body+s[i:]

def insight(title, body):
    return '<div class="v3199-insight"><b>'+escape(title)+'</b><p>'+escape(body)+'</p></div>'

def business(s):
    if 'v3199-growth' in s or not all(x in s for x in ('phr-snapshot-minbusiness','VSIP III','Bắc Tân Uyên 1','3.550 tỷ','32,85%')):return s
    s=s.replace('Hoạt động kinh doanh &amp; quỹ đất</h2>','Hoạt động kinh doanh &amp; động lực tăng trưởng</h2>',1)
    return append_section(s,'phr-snapshot-minbusiness',growth_html('PHR'))

def plain(v):return unescape(re.sub(r'<[^>]*>','',v)).strip()

def earnings(s):
    if 'v3199-earnings-grid' in s or 'phr-snapshot-minkq' not in s:return s
    # Read the same existing quarterly table; no hardcoded alternate financial series.
    match=re.search(r'<tr[^>]*>\s*<td[^>]*>LN thuần HĐKD</td>(.*?)</tr>',s,re.S)
    if not match:return s
    cells=[plain(x) for x in re.findall(r'<td[^>]*>(.*?)</td>',match[1],re.S)]
    if len(cells)!=5 or not all(re.fullmatch(r'[+−\-]?[0-9.,]+%?',v) for v in cells):return s
    anchor='<div class="mini">LNST cổ đông mẹ</div>'
    if s.count(anchor)!=1:return s
    start=s.rfind('<div class="sub">',0,s.index(anchor)); grid='<div class="grid g3">'
    if start<0 or grid not in s[:start]:return s
    def tone(v):return 'red' if v.startswith(('-', '−')) else 'green' if v.startswith('+') else ''
    card='<div class="sub"><div class="mini">LN thuần HĐKD</div><div class="metric">'+escape(cells[2])+' <span class="'+tone(cells[3])+'" style="font-size:14px">'+escape(cells[3])+'</span></div><div class="mini">YoY · QoQ '+escape(cells[4])+'</div></div>'
    return (s[:start]+card+s[start:]).replace(grid,'<div class="grid g4 v3199-earnings-grid">',1)

def cash(s):
    if 'v3199-cash-insight' in s or not all(x in s for x in ('phr-snapshot-mincash','0,81%','4,49x','10,7%','53,0%')):return s
    marker='Khoản đầu tư giữ đến đáo hạn chưa được xác minh toàn bộ là tiền gửi có thể sử dụng ngay.</div>'
    if s.count(marker)!=1:return s
    return s.replace(marker,marker+'<div class="v3199-cash-insight">'+insight('Đánh giá sức khỏe tài chính','Tỷ lệ vay tài chính thấp và hệ số thanh toán hiện hành cao cho thấy bộ đệm tài chính theo snapshot. Tuy nhiên, CFO/LNST quý thấp và CFO 9 tháng giảm cho thấy dòng tiền kinh doanh chưa theo kịp lợi nhuận ghi nhận. Cần đối chiếu công nợ, dòng tiền đầu tư và khoản tiền thực thu; không mặc định toàn bộ đầu tư ngắn hạn là tiền sẵn dùng.')+'</div>',1)

def quality(s):
    if 'v3199-insight' in s or not all(x in s for x in ('phr-snapshot-minprofit','88,0%','15,31%','23,61%')):return s
    return append_section(s,'phr-snapshot-minprofit',insight('Chất lượng tăng trưởng','Biên lợi nhuận gộp Q3 thấp hơn cả cùng kỳ và quý trước. Lợi nhuận khác chiếm phần lớn LNTT; phần LN thuần HĐKD còn bao gồm tài chính và liên kết. Tách các khoản thu hữu hạn khi đánh giá sức sinh lời thường xuyên; chưa đủ dữ liệu chuẩn hóa EPS.'))

def broker(s):
    if 'v3199-broker-note' in s or not all(x in s for x in ('FPTS','TCBS','BSC','1.947','499','481')):return s
    return s+'<div class="v3199-broker-note">'+insight('Vì sao dự báo có thể khác nhau?','FPTS dự báo LNST 2028 thấp hơn 2027 khoảng 75,3% theo số liệu hiển thị. Chênh lệch giữa các CTCK có thể đến từ thời điểm ghi nhận bồi thường, giả định cao su, dự án KCN và phạm vi LNST. Chưa đối chiếu báo cáo gốc nên không quy kết giả định cho từng CTCK. Phương pháp định giá và luận điểm riêng: chưa xác minh; không tự tạo giá mục tiêu.')+'</div>'

def flow_note(assessment):
    values=assessment.get('values',())
    if len(values)!=3:return ''
    def phrase(v,label):
        try:
            if v is None or not math.isfinite(float(v)):return label+': chưa đủ dữ liệu.'
            n=float(v);t='mua ròng' if n>0 else 'bán ròng' if n<0 else 'cân bằng'
            return label+': '+t+' '+f'{abs(n)/1e9:,.2f}'.translate(str.maketrans(',.','.,'))+' tỷ.'
        except (TypeError,ValueError,OverflowError):return label+': chưa đủ dữ liệu.'
    return ' '.join(phrase(v,k) for k,v in zip(('Phiên gần nhất có dữ liệu','10 phiên','20 phiên'),values))+' Chỉ nhận định trên kỳ đủ dữ liệu; dấu ròng không tự chứng minh xu hướng tích lũy hoặc rút vốn.'

NEWS_IMPACTS={
'Thị trường sắp bước qua “vùng trũng” thông tin':'Theo dõi kết quả 9 tháng, dòng tiền thực thu và tiến độ chuyển đổi đất của PHR; không suy từ kỳ vọng thị trường sang lợi nhuận đã ghi nhận.',
'Cổ phiếu khu công nghiệp đón kỳ vọng mới sau đàm phán Việt - Mỹ':'Nhu cầu đất công nghiệp có thể hỗ trợ triển vọng chuyển đổi đất; mức hưởng lợi phụ thuộc pháp lý, tiến độ và hợp đồng của PHR.',
'Chọn cổ phiếu cho năm 2027':'Thông tin triển vọng nhóm cao su là cơ sở đặt câu hỏi về quỹ đất và chuyển đổi đất, không phải xác nhận PHR sẽ tăng lợi nhuận.',
'Những cổ phiếu VN100 có thể vắng mặt tại Prime Board':'Cần theo dõi tiêu chí free-float và danh sách chính thức; mô phỏng không phải quyết định phân loại.',
'Bất động sản công nghiệp: Cung tăng, cầu tăng!':'Dự báo lợi nhuận 2027 cần kiểm chứng với lịch bồi thường, bàn giao và phạm vi dự phóng; không coi dự báo là thực tế.',
}

def news_impact(row):
    title=str(row.get('title','')).strip().replace('–','-').replace('—','-')
    v=NEWS_IMPACTS.get(title)
    if not v:return ''
    return '<div class="v3199-news-impact"><b>Ý nghĩa đối với PHR · nhận định tham khảo</b><div>'+escape(v)+'</div></div>'

def event_watch():
    return 'Theo dõi (chưa có lịch chính thức): thanh toán VSIP III; bàn giao Bắc Tân Uyên 1; công bố BCTC quý IV/2026; pháp lý dự án mới. Không gán ngày sự kiện khi chưa xác minh.'

def risk(s):
    if 'v3199-risk-insight' in s or 'phr-snapshot-minrisk' not in s:return s
    return append_section(s,'phr-snapshot-minrisk','<div class="v3199-risk-insight">'+insight('Điều gì làm thay đổi luận điểm?','Nếu tiền thực thu và lợi nhuận thường xuyên cải thiện, luận điểm về tăng trưởng sẽ có thêm căn cứ. Nếu khoản thu hữu hạn chuyển kỳ hoặc biên lợi nhuận suy giảm, cần đánh giá lại kỳ vọng. Trạng thái kiểm chứng chỉ được đổi khi có tài liệu hoặc số liệu xác nhận; không đánh đồng dự báo với tiến độ thực tế.')+'</div>')


def summary(s):
    if 'v3199-summary-insight' in s or not all(x in s for x in ('phr-snapshot-top','426,5 tỷ','88,0%','46,1 tỷ')):return s
    i=s.rfind('</div>')
    if i<0:return s
    return s[:i]+'<div class="v3199-summary-insight">'+insight('Luận điểm nhanh · snapshot Q3/2026','Quỹ đất và cơ cấu vay thấp là lợi thế cần theo dõi. Tăng trưởng lợi nhuận hiện phụ thuộc nhiều vào thu nhập khác, trong khi biên gộp và CFO suy giảm. Kết luận kỹ thuật và điểm hệ thống được lấy độc lập từ engine EOD; không dùng snapshot nghiên cứu thay cho tín hiệu.')+'</div>'+s[i:]


def score_note(result):
    def num(x):
        try:
            v=float(x)
            return v if math.isfinite(v) else None
        except (ValueError,TypeError,OverflowError):return None
    system=num(result.get('system')); fa=num(result.get('fa')); ta=num(result.get('ta')); scale=num(result.get('fa_scale',100))
    val='—' if system is None else f'{system:.1f}'.rstrip('0').rstrip('.').replace('.',',')+'/100'
    note='Điểm hệ thống lấy trực tiếp từ engine hiện có; không suy từ tổng điểm.'
    if fa is not None and ta is not None and scale and scale>0 and fa/scale>=.7 and ta<40:
        note+=' FA và TA đánh giá các khía cạnh khác nhau: điểm cơ bản cao không đồng nghĩa xu hướng giá đang tích cực.'
    if system is None:note+=' Chưa có điểm hệ thống hợp lệ.'
    contrast = '<div class="v3204-score-contrast">FA cao · TA thấp</div>' if fa is not None and ta is not None and scale and scale>0 and fa/scale>=.7 and ta<40 else ''
    return ('<div class="v3204-score-note">'+contrast+'<details><summary><b>Điểm hệ thống: '+escape(val)+'</b></summary><div>'+escape(note)+'</div></details></div>')
