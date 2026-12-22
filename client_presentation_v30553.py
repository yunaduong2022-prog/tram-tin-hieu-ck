"""Customer-only presentation and read-only PNG export. No network or publishing."""
import hashlib,json,os,re,io,math
from datetime import date
from pathlib import Path

# The exact three public-source summaries already manually checked and shipped in 3.0.5.5.1.
# New collector content is never eligible automatically. This is not a research approval.
PUBLIC_FINGERPRINTS = {'GVR': ('b9cc8b389bf517f11df9f6b8a3e0e9f6d706367434c294e882b2e58f16303802', '8ab04bcc3ec22ff7339fbfd78ee2fc2ca83105f3c1f37b043d00826bacf65288', '7309b4ad417080026e1d6eadc0a89303a03fa027c8b6f2face6ad636a12828d1')}
PUBLIC_FINGERPRINTS["GVR"] += ('32a4a36b056c321a38b2549ad20340a8370f0e491cec13d3075610033b38589b', '67773b1095bbc1cef37e243f31e43278f98f4fdafe3eab826ad21a150c9f541c', 'a297c95b745da7f7f925d076a7ece9f1caaad1682b8ac34c9b258395cb288918', 'a63aafdfaadddbcdc373df1e14b77a5d31f30b51fde15c49720420c9bda90d1e', '5e689ce4ae3d03d484f7cd5d66b456fc7c4e1b94ea37cee0f5da2356172dd6cb', 'b97dc2ba297b9c535fbedc7158e7a4166efbc4827e97e4aa97bec0634c22da15', '60dc5cd236487bbb25cea25a999d4c1a84d8baf7d6d3c2af53f2e366f9a55bba', '37030d3b5017d34d0a6eab9e56d709048fd6da7549b4d1f54f232394605fabe6')

def fingerprint(code,item):
    fields=[code]+[item.get(k) for k in ('type','text','source','date','url')]
    if 'topic' in item or 'quarter_growth' in item:fields.extend([item.get('topic'),item.get('quarter_growth')])
    return hashlib.sha256(json.dumps(fields,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def public_allowed(code,item):
    return fingerprint(code,item) in PUBLIC_FINGERPRINTS.get(code,())

def date_label(value):
    try:return date.fromisoformat(str(value)).strftime('%d/%m/%Y')
    except (ValueError,TypeError):return str(value or '')

def source_name(value):
    return str(value or '').split(' · ')[0]

def item_label(item):
    if item['kind']=='FA':return 'Dữ liệu tài chính · '+date_label(item['date'])
    prefix='Dự phóng ' if item['kind']=='public_forecast' else 'Theo '
    return prefix+source_name(item.get('source'))+' · '+date_label(item['date'])

def client_body(item):
    """Display attribution/period in the prose, never a separate source caption.

    Preserve the underlying evidence and approval state. No inference or rewriting of numbers.
    """
    text=str(item['text']); kind=item.get('kind'); period=str(item.get('date') or '')
    if kind=='FA':
        # The quarterly series already spells out its periods; other FA values need an explicit period.
        if period and period.casefold() not in text.casefold():
            text=f'{period}: {text}'
        return text
    name=source_name(item.get('source')).strip()
    if kind=='public_forecast' and not re.search(r'dự (?:phóng|báo|kiến)|kỳ vọng|ước tính',text,re.I):
        return (f'Dự phóng {name}: ' if name else 'Dự phóng: ')+text
    if name and name.casefold() not in text.casefold():
        return f'Theo {name}: {text}'
    return text


def source_groups(model,notes):
    """Group dated report links and FA periods once, for both web and image.

    Only data already present in the client model is included. No pending/legacy lookup.
    """
    import research_data_v301 as R
    groups={}
    for r in [x for side in ('thesis','risks') for x in notes.get(side,[])]+model['public']:
        name=source_name(r.get('source')).strip();u=R.source_url(r.get('url'))
        if name and u:
            entry=(str(r.get('date') or ''),u)
            if entry not in groups.setdefault(name,[]):groups[name].append(entry)
    periods=set()
    for block in (model.get('growth'),model.get('valuation')):
        if block and block.get('period'):periods.add(str(block['period']))
    for side in model['sections'].values():
        for items in side.values():
            for item in items:
                if item.get('kind')=='FA' and item.get('date'):periods.add(str(item['date']))
    return [(name,sorted(entries)) for name,entries in groups.items()], sorted(periods)


def source_footer(model,notes,linked=False):
    from urllib.parse import quote
    from research_ui_v30552 import md
    groups,periods=source_groups(model,notes); parts=[]
    for name,entries in groups:
        if linked:
            # Distinct documents on the same day retain separate links.
            counts={d:sum(x[0]==d for x in entries) for d,_ in entries}; seen={};labels=[]
            for stamp,u in entries:
                seen[stamp]=seen.get(stamp,0)+1
                label=(date_label(stamp) or 'Báo cáo')+(f' ({seen[stamp]})' if counts[stamp]>1 else '')
                labels.append(f'[{md(label)}]({quote(u,safe=":/?&=%#@+-._")})')
            parts.append(md(name)+' ('+', '.join(labels)+')')
        else:
            dates=list(dict.fromkeys(date_label(d) or 'Báo cáo' for d,_ in entries))
            parts.append(name+' ('+', '.join(dates)+')')
    if periods:
        fa='Dữ liệu tài chính MIN Chứng Khoán ('+', '.join(date_label(d) for d in periods)+')'
        parts.append(md(fa) if linked else fa)
    elif model.get('sector'):
        parts.append('Dữ liệu tài chính MIN Chứng Khoán')
    return parts


def admin_allowed(st):
    # Optional preconfigured Streamlit OIDC identity. No password or roles in client state/URL.
    allowed={e.strip().casefold() for e in os.environ.get('MIN_RESEARCH_ADMIN_EMAILS','').split(',') if e.strip()}
    if not allowed:return False
    try:
        return bool(st.user.is_logged_in and st.user.get('email_verified') is True and str(st.user.get('email','')).casefold() in allowed)
    except Exception:return False  # Auth unavailable: never expose the internal panel.

def admin_panel(st,code,notes,groups,root):
    if not admin_allowed(st):return
    import research_context_v30551 as C
    import research_data_v301 as R
    from research_publish_v3055 import render_center
    with st.expander('Quản trị nghiên cứu · V3.0.5.5.3'):
        st.caption('Chế độ nội bộ · không xuất vào ảnh khách hàng.')
        legacy=C.legacy_note(code,root)
        if legacy:st.markdown('**Nhận định đầu tư riêng trước đây**');st.text(legacy)
        for r in C.reports(code,root):st.text(f"{r['broker']} · {r.get('date') or 'Chưa rõ ngày'} · {r['title']}")
        for r in R.drivers(code,groups,root):st.text(r['Nội dung'])
        for r in C.public_context(code,root):
            if not public_allowed(code,r):st.text('Chờ kiểm chứng: '+r['text'])
    render_center(code,notes)

DISCLAIMER='Thông tin phục vụ nghiên cứu và tham khảo, không phải khuyến nghị đầu tư.'

def research_export_model(m,notes,name,asof):
    import research_ui_v30552 as U
    sections=[]
    for side,title in [('thesis','LUẬN ĐIỂM & ĐỘNG LỰC TĂNG TRƯỞNG'),('risks','RỦI RO CẦN THEO DÕI')]:
        rows=[]
        for topic,items in m['sections'][side].items():
            for item in items:rows.append((topic,client_body(item)))
        sections.append((title,rows))
    metrics=[];v=m['valuation']
    if v:
        metrics=[(k,U.fmt(v['values'][k])+('x' if k in ('P/E','P/B') else '%' if k=='ROE (%)' else '')) for k in ('P/E','P/B','ROE (%)','Điểm FA') if k in v['values']]
    sources=source_footer(m,notes)
    forecasts=[(f['source'],date_label(f['date']),[(str(y)+'F',U.fmt(val)+' tỷ'+(' (ước tính)' if status.startswith('Tính') else '')) for y,val,status in f['values']]) for f in U.forecast_rows(m['public'])]
    growth=list(m['growth']['values'].items()) if m['growth'] else []
    return dict(code=m['code'],name=name,asof=str(asof),subtitle=m['lens'][0],sections=sections,metrics=metrics,metric_date=date_label(v['period']) if v else '',sources=sources,forecasts=forecasts,growth=growth)

def event_export_model(code,name,entries,asof):
    statuses={'confirmed':'Đã công bố','tentative':'Dự kiến theo công bố','estimated':'Ước tính từ lịch sử'}
    rows=[]
    for r in entries:
        dates=date_label(r['start'])+(' – '+date_label(r['end']) if r['end']!=r['start'] else '')
        source=str(r.get('source',''));published=date_label(r.get('published'))
        if r.get('basis'):source+=' ('+', '.join(date_label(b['date']) for b in r['basis'])+')'
        rows.append((dates,r['kind']+' · '+r['title'],r.get('detail',''),statuses[r['status']]+' · '+source+(' · '+published if published else '')))
    return dict(code=code,name=name,asof=str(asof),subtitle='Sự kiện sắp tới · 90 ngày',events=rows,sources=sorted({str(r.get('source','')) for r in entries if r.get('source')}))

def _font(size,bold=False):
    from PIL import ImageFont
    names=['DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf','NotoSans-Bold.ttf' if bold else 'NotoSans-Regular.ttf']
    # No bundled font files; support Linux and Windows.
    win=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'/('arialbd.ttf' if bold else 'arial.ttf')
    for name in names+[str(win)]:
        try:return ImageFont.truetype(name,size)
        except OSError:continue
    raise OSError('Cần font Unicode DejaVu Sans hoặc Noto Sans để xuất ảnh tiếng Việt.')

def png(model,logo=None):
    """Pure PIL renderer: dark branded layout, dynamic height, bounded memory and explicit omissions."""
    from PIL import Image,ImageDraw
    W=1200;bg='#151922';panel='#1d2430';muted='#a9b5c5';fg='#edf1f7';green='#63c9a5';red='#e47878';gold='#e8c47c'
    fonts={k:_font(s,b) for k,s,b in [('brand',30,True),('title',34,True),('head',24,True),('body',22,False),('small',18,False)]}
    measure=ImageDraw.Draw(Image.new('RGB',(1,1)))
    def wrap(text,style,width):
        f=fonts[style];out=[]
        for paragraph in str(text).splitlines() or ['']:
            line=''
            for word in paragraph.split():
                if measure.textlength(word,font=f)>width:
                    if line:out.append(line);line=''
                    chunk=''
                    for ch in word:
                        if chunk and measure.textlength(chunk+ch,font=f)>width:out.append(chunk);chunk=''
                        chunk+=ch
                    line=chunk;continue
                s=(line+' '+word).strip()
                if line and measure.textlength(s,font=f)>width:out.append(line);line=word
                else:line=s
            out.append(line)
        return out
    ops=[]
    def text(x,y,t,style='body',color=fg,width=1100):
        step=fonts[style].size+9
        for line in wrap(t,style,width):ops.append(('text',(x,y),line,style,color));y+=step
        return y
    def rect(x1,y1,x2,y2,c):ops.append(('rect',(x1,y1,x2,y2),c))
    y=32; y=text(114 if logo else 40,y,'TRẠM TÍN HIỆU | MIN CHỨNG KHOÁN','brand',gold,1020);y+=5
    y=text(40,max(y,100 if logo else y),model['code']+' · '+model['name'],'title',fg,1120)+6
    y=text(40,y,model['subtitle']+' · Ngày xem '+date_label(model['asof']),'small',muted,1120)+18
    if 'events' in model:
        rows=model['events'];n=min(len(rows),12)
        for dates,title,detail,status in rows[:n]:
            start=y; y=text(45,y,dates,'head',gold,1110);y=text(45,y,title,'head',fg,1110);y=text(45,y,detail,'body',fg,1110);y=text(45,y,status,'small',muted,1110)+18
            rect(40,y-8,1160,y-7,'#384455')
        if not rows:y=text(45,y,'Chưa có lịch sự kiện được xác nhận.','body',muted)+8
        if len(rows)>n:y=text(45,y,f'Ảnh hiển thị {n}/{len(rows)} sự kiện. Xem đầy đủ trên MIN Chứng Khoán.','small',muted)+8
        y=text(40,y,'Lịch sự kiện có thể được điều chỉnh theo thông báo mới.','small',muted)+8
    else:
        for i,(label,val) in enumerate(model['metrics']):
            x=40+i*280;rect(x,y,x+264,y+88,panel);text(x+12,y+8,label,'small',muted,240);text(x+12,y+35,val,'head',fg,240)
        if model['metrics']:y+=96;y=text(40,y,'Dữ liệu tài chính tại '+model['metric_date'],'small',muted)+18
        ends=[]
        for i,(heading,rows) in enumerate(model['sections']):
            x=40+i*568;z=text(x,y,heading,'head',green if i==0 else red,540)+10
            if not rows:z=text(x,z,'Chưa có thông tin phân tích phù hợp.','body',muted,540)+10
            prev=None
            for topic,body,*_legacy_source in rows[:10]:
                if topic!=prev:z=text(x,z,topic,'head',fg,540)+4;prev=topic
                if len(body)>850:body=body[:850]+'… (xem đầy đủ trên web)'
                z=text(x,z,body,'body',fg,540)+12
            if len(rows)>10:z=text(x,z,'Còn nội dung trên web.','small',muted,540)
            ends.append(z)
        y=max(ends)+15
        growth=model['growth']
        if growth:
            y=text(40,y,'Tăng trưởng LNST công ty mẹ so với cùng kỳ (%)','head',fg)+8
            vals=[float(v) for _,v in growth];lo=min(0,*vals);hi=max(0,*vals);span=max(hi-lo,1);top=y+20;h=144;zero=top+hi/span*h
            rect(40,int(zero),1160,int(zero)+1,'#536071');slot=1120/len(vals)
            for i,((label,_),v) in enumerate(zip(growth,vals)):
                x=int(40+i*slot+slot*.24);w=int(slot*.52);other=zero-v/span*h;rect(x,int(min(zero,other)),x+w,max(int(max(zero,other)),int(min(zero,other))+1),green if v>=0 else red)
                text(x, max(y,int(other)-25) if v>=0 else int(other)+1, f'{v:g}%'.replace('.',','),'small',fg,w+50);text(x,top+h+27,label,'small',muted,w+40)
            y=top+h+65
        for broker,stamp,rows in model['forecasts'][:4]:
            y=text(40,y,'Dự phóng LNST · '+broker,'head',fg)+5
            y=text(40,y,'   |   '.join(k+': '+v for k,v in rows),'body',fg)+12
    y=text(40,y,'Nguồn: '+(' · '.join(model['sources']) or 'Chưa có nguồn phù hợp'),'small',muted,1120)+8
    y=text(40,y,DISCLAIMER,'small',muted,1120)+28
    if y>16000:raise ValueError('Nội dung quá dài để xuất ảnh an toàn.')
    im=Image.new('RGB',(W,max(y,320)),bg);d=ImageDraw.Draw(im)
    for op in ops:
        if op[0]=='rect':d.rectangle(op[1],fill=op[2])
        else:_,xy,t,style,c=op;d.text(xy,t,font=fonts[style],fill=c)
    if logo is not None and isinstance(logo,Image.Image):
        icon=logo.convert('RGB');icon.thumbnail((62,62));im.paste(icon,(40,28))
    out=io.BytesIO();im.save(out,format='PNG');return out.getvalue()

def download(st,model,kind):
    key='min_client_png_'+kind; signature=hashlib.sha256(json.dumps(model,ensure_ascii=False,default=str,sort_keys=True).encode()).hexdigest()
    saved=st.session_state.get(key)
    if saved and saved[0]!=signature:st.session_state.pop(key,None);saved=None
    if st.button('Tạo ảnh '+('phân tích' if kind=='research' else 'sự kiện'),key=key+'_prepare'):
        try:
            from brand import page_icon
            saved=(signature,png(model,page_icon()));st.session_state[key]=saved
        except (ImportError,OSError,ValueError,TypeError):st.info('Chưa thể tạo ảnh trên máy chủ. Bạn vẫn có thể sử dụng giao diện nghiên cứu.')
    if saved:st.download_button('Tải PNG',data=saved[1],file_name=f"MIN_{model['code']}_{kind}_{model['asof']}.png",mime='image/png',key=key+'_download')
