"""Evidence-based narrative, no probability or untested prediction."""
from html import escape
import math

def comparison_text(b, tf):
    """Describe the existing close-to-close comparison, without recomputing it."""
    from vnindex_brief import fmt
    import math
    unit={'D':'phiên','W':'tuần','M':'tháng','Q':'quý'}[tf]
    pct=b.get('pct'); change=b.get('change')
    if pct is None or not math.isfinite(pct):
        return f'VNINDEX chưa đủ dữ liệu so sánh với {unit} trước'
    direction='tăng' if pct>0 else 'giảm' if pct<0 else 'không đổi'
    if pct==0:
        value='không đổi (0,00%)'
    elif change is not None and math.isfinite(change):
        value=f'{direction} {fmt(abs(change))} điểm ({fmt(pct,2,True)}%)'
    else:
        value=f'{direction} {fmt(abs(pct))}%'
    return f'VNINDEX {value} so với {unit} trước'


def sector_names(rows, positive):
    """Use only the existing selected-period return rankings, never RS trails."""
    result=[]
    for row in rows:
        codes={}
        for code, value in row.get('all_codes', row.get('codes', [])):
            try:
                value=float(value)
            except (TypeError, ValueError):
                continue
            if math.isfinite(value) and (value>0 if positive else value<0):
                codes[str(code)]=value
        ordered=sorted(codes, key=lambda code: (-codes[code] if positive else codes[code], code))[:2]
        result.append(str(row['name']) + (' ('+', '.join(ordered)+')' if ordered else ''))
    return '; '.join(result)


def context_html(b,br,comp,liq,flow,tf):
    from vnindex_brief import fmt, money_fmt, ranked
    unit={'D':'phiên','W':'tuần','M':'tháng','Q':'quý'}[tf]
    pct=b.get('pct');v=b.get('view') or {};state=v.get('state');trend=b.get('state','Chưa đủ dữ liệu')
    if pct is None:title='Chưa đủ dữ liệu biến động'
    elif pct>0 and state=='giảm':title='Hồi phục trong xu hướng giảm'
    elif pct<0 and state=='tăng':title='Điều chỉnh trong xu hướng tăng'
    elif pct>0:title='Chỉ số tăng trong kỳ'
    elif pct<0:title='Chỉ số giảm trong kỳ'
    else:title='Chỉ số đi ngang trong kỳ'
    context=f'{comparison_text(b,tf)}. Xu hướng kỹ thuật {unit}: {trend.lower()}.'
    if tf=='D' and b.get('streak'):context+=f' Nhịp tăng sau {b["streak"]} phiên giảm liên tiếp.'
    if tf!='D' and not b.get('complete',True):context+=' Kỳ đang hình thành.'
    parts=[f'<div style="font-size:16px;font-weight:700;margin:4px 0 8px">{escape(title)}</div>']
    def paragraph(name,text):parts.append(f'<div style="margin:5px 0"><b>{escape(name)}:</b> {escape(text)}</div>')
    paragraph('Bối cảnh',context)
    text=''
    if br and br.get('up',0)+br.get('down',0)+br.get('flat',0)>0:
        total=br['up']+br['down']+br['flat']; spread=(br['up']-br['down'])/total
        scope='HOSE' if br.get('scope') in ('SSI_DAILY_INDEX','HOSE_PUBLISHED_ARCHIVE') else 'mẫu HOSE'
        strength='gần cân bằng' if abs(spread)<.10 else 'nghiêng tăng' if spread>0 else 'nghiêng giảm'
        text=f'Độ rộng {scope} {strength} ({br["up"]} tăng/{br["down"]} giảm/{br["flat"]} đứng giá). '
    else:text='Chưa đủ dữ liệu độ rộng. '
    if comp is not None:text+=f'GTGD HOSE {fmt(comp,2,True)}% so với bình quân kỳ đối chiếu.'
    elif liq and liq.get('compare') is not None:text+=f'GTGD ước tính rổ cố định {fmt(liq["compare"],2,True)}% so với TB20; không phải toàn HOSE.'
    else:text+='Chưa đủ dữ liệu so sánh thanh khoản.'
    if pct is not None and pct>0 and ((comp is not None and comp<0) or (comp is None and liq and liq.get('compare') is not None and liq['compare']<0)):text+=' Nhịp tăng chưa được thanh khoản xác nhận mạnh.'
    paragraph('Chất lượng vận động',text)
    strong,weak=ranked(b,1);rot=b.get('rotation',{}).get('trails',{});quality=b.get('rotation',{}).get('quality',{})
    parts.append('<div style="margin:5px 0"><b>Luân chuyển ngành:</b></div>')
    for rows, positive, label, cls, empty in (
        (strong, True, 'Nhóm dẫn sóng theo giá', 'pos', 'Chưa có nhóm đạt tiêu chí.'),
        (weak, False, 'Nhóm yếu theo giá', 'neg', 'Chưa có nhóm giảm đủ mẫu.'),
    ):
        content=sector_names(rows,positive)
        parts.append(f'<div class="{cls}" style="margin:3px 0"><b>{label}:</b> {escape(content+"." if content else empty)}</div>')
    text=''
    if rot:
        n=sum(x['state']=='Dẫn sóng' for x in rot.values());m=sum(x['state']=='Mới nổi' for x in rot.values());text+=f'Bản đồ RS: {n} dẫn sóng, {m} mới nổi trên {len(rot)} nhóm đủ mẫu. '
    confirmed=[x['name'] for x in strong if quality.get(x['name'],{}).get('change',0)>0]
    if confirmed:text+='GTGD ước tính cùng mẫu cải thiện: '+', '.join(confirmed)+'. '
    text+='Hiệu suất giá và GTGD không phải dòng tiền mua ròng.'
    parts.append(f'<div style="margin:5px 0">{escape(text)}</div>')
    if tf!='D':
        f=flow.get('foreign');p=flow.get('proprietary');parts_flow=[]
        for name,x in [('Khối ngoại',f),('Tự doanh',p)]:
            parts_flow.append(f'{name} {money_fmt(x["net"],2,True)} tỷ đồng' if x else f'{name} chưa đủ lịch sử cả kỳ')
        paragraph('Giao dịch tổ chức','; '.join(parts_flow)+'. Không phải tín hiệu đảo chiều độc lập.')
    if tf!='D':parts.append('<div class="mi-title" style="margin-top:9px">KỊCH BẢN THEO DÕI</div>')
    return ''.join(parts)
