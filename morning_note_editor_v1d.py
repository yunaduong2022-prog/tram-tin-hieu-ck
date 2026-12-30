"""MIN narrative and conservative company name attribution."""
import csv,re
from collections import defaultdict
from functools import lru_cache

# Brand aliases verified by directory / listing references; never infer a ticker from arbitrary words.
ALIASES={'sunshine group':'KSF','novaland':'NVL','bacabank':'BAB','hoang anh gia lai':'HAG','hagl':'HAG','tap doan hoa phat':'HPG','vingroup':'VIC','vinamilk':'VNM'}

@lru_cache(maxsize=2)
def company_names():
    from morning_note_v1 import ROOT,fold
    names=defaultdict(set)
    try:
        with (ROOT/'data'/'company_directory.csv').open(encoding='utf-8-sig',newline='') as f:
            for row in csv.DictReader(f):
                code=row.get('symbol','').strip().upper();name=fold(row.get('company_name',''))
                name=re.sub(r'^(?:(?:cong ty|co phan|tnhh|tap doan|tong cong ty)\s+)+','',name).strip()
                if code and len(name)>=10 and len(name.split())>=2:names[name].add(code)
    except OSError:pass
    out={k:next(iter(v)) for k,v in names.items() if len(v)==1};out.update(ALIASES);return out

def company_name_hits(title):
    from morning_note_v1 import fold
    text=fold(title)
    return list(dict.fromkeys(code for name,code in company_names().items() if re.search(r'(?<!\w)'+re.escape(name)+r'(?!\w)',text)))

def editorial_note(row):
    # Compatibility entrypoint; V1H removes the old editorial boilerplate.
    from morning_note_editor_v1h import clean_story
    return clean_story(row)


def market_narrative(facts):
    """Use only same-session facts from MIN, with source caveats kept below the text."""
    f={k:v for k,v,s in facts}; sentences=[]
    b=re.fullmatch(r'(\d+) tăng · (\d+) giảm · (\d+) đứng giá',f.get('Độ rộng HOSE',''))
    if b:
        up,down,flat=map(int,b.groups()); lead='Áp lực bán chiếm ưu thế' if down>up else 'Sắc xanh chiếm ưu thế' if up>down else 'Số mã tăng và giảm cân bằng'
        ends=re.fullmatch(r'(\d+) trần · (\d+) sàn',f.get('Trần/sàn HOSE',''))
        detail=f', trong đó {ends[1]} mã tăng trần và {ends[2]} mã giảm sàn' if ends else ''
        sentences.append(f'{lead} với {down} mã giảm, {up} mã tăng và {flat} mã đứng giá trên HOSE{detail}.')
    def amount(k):
        v=f.get(k,'');m=re.fullmatch(r'([+-]?\d[\d.,]*) tỷ',v)
        if not m:return None
        n=m.group(1);return n, float(n.replace('.','').replace(',','.'))
    tv=amount('GT giao dịch HOSE')
    if tv and tv[1]>=0:
        match,deal=amount('GT khớp lệnh HOSE'),amount('GT thỏa thuận HOSE')
        if match and deal and match[1]>=0 and deal[1]>=0 and abs(match[1]+deal[1]-tv[1])<=.16:
            share=f.get('Tỷ trọng thỏa thuận',''); detail=f' ({share} tổng GTGD)' if re.fullmatch(r'\d+(?:,\d+)?%',share) else ''
            comps=[(label,f.get(key,'')) for key,label in [('Khớp lệnh so phiên trước','so với phiên trước'),('Khớp lệnh so TB20','so TB20')] if re.fullmatch(r'[+-]?\d+(?:,\d+)?%',f.get(key,''))]
            change=' ('+'; '.join(v+' '+label for label,v in comps)+')' if comps else ''
            sentences.append(f'Tổng giá trị giao dịch HOSE đạt {tv[0]} tỷ đồng, gồm khớp lệnh {match[0]} tỷ đồng{change} và thỏa thuận {deal[0]} tỷ đồng{detail}.')
        else:
            sentences.append(f'Tổng giá trị giao dịch trên HOSE đạt {tv[0]} tỷ đồng; chưa xác minh cơ cấu giao dịch.')
    flows=[]
    for k,label in [('Khối ngoại HOSE','Khối ngoại'),('Tự doanh HOSE','Tự doanh')]:
        a=amount(k)
        if a:
            n,v=a;flows.append(f'{label} '+('mua ròng' if v>0 else 'bán ròng' if v<0 else 'giao dịch ròng')+f' {n.lstrip("+-")} tỷ đồng')
    if flows:sentences.append(' '.join(flows[:1])+(' và '+flows[1][0].lower()+flows[1][1:] if len(flows)>1 else '')+'.')
    return ' '.join(sentences) or 'Chưa đủ số liệu cùng phiên để tổng hợp diễn biến thị trường.'
