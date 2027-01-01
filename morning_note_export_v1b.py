"""Portrait share card using the same snapshot, no external graphics/font downloads."""
from io import BytesIO
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
import os
import re
import unicodedata
from morning_note_editor_v1h import display_groups,public_cautions,draft_notice,lead_kpi,lead_heading
from morning_note_editor_v1c import HIGHLIGHT
from morning_note_contact import NAME,ROLE,COMPANY,PHONE,TAGLINE,qr_image,PUBLIC_SOURCE_LINE


def make_image(day,quotes,session,facts,groups,status,dark=False,opinion=''):
    from morning_note_v1 import ROOT,LABELS,WEEK,fmt,pct,signed_points
    from morning_note_unified_v1j10j import public_for_export
    groups=public_for_export(groups,day)
    W=1440; M=40; GAP=18
    def font(size,bold=False):
        win=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'/('arialbd.ttf' if bold else 'arial.ttf')
        linux=Path('/usr/share/fonts/truetype/dejavu')/('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')
        for path in (win,linux):
            if path.exists():return ImageFont.truetype(str(path),size)
        return ImageFont.truetype('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf',size)
    f={k:font(s,b) for k,s,b in [('brand',25,True),('hero',72,True),('date',25,True),('label',22,True),('price',40,True),('change',23,True),('section',30,True),('title',28,True),('body',26,False),('body_bold',26,True),('small',19,False),('big',61,True)]}
    bg='#10231e' if dark else '#edf3f0'
    panel='#182e28' if dark else '#ffffff'
    line='#315348' if dark else '#d8e6de'
    img=Image.new('RGB',(W,10000),bg); d=ImageDraw.Draw(img)
    ink='#edf7f1' if dark else '#193348'; muted='#a6c3b5' if dark else '#52645f'; gold='#f7d978'; white='#ffffff'
    def text(x,y,s,key='body',fill=ink):
        d.text((x,y+f[key].getmetrics()[0]),unicodedata.normalize('NFC',str(s)),font=f[key],fill=fill,anchor='ls')
    def wrap(s,key,width):
        lines=[]; line=''
        for word in str(s).split():
            new=(line+' '+word).strip()
            if d.textlength(new,font=f[key])<=width:line=new
            else:
                if line:lines.append(line)
                line=''
                for char in word:
                    if d.textlength(line+char,font=f[key])>width:
                        lines.append(line);line=''
                    line+=char
        if line:lines.append(line)
        return lines
    def block(x,y,s,key,width,fill=ink):
        step=f[key].size+8
        for ln in wrap(s,key,width):text(x,y,ln,key,fill);y+=step
        return y
    def rr(x,y,w,h,fill,outline=None):d.rounded_rectangle((x,y,x+w,y+h),radius=15,fill=fill,outline=outline,width=2)
    def grad(x,y,w,h):
        for j in range(w):
            t=j/max(1,w-1); color=tuple(int(a+(b-a)*t) for a,b in zip((5,48,55),(8,107,65)))
            d.line((x+j,y,x+j,y+h),fill=color)
    def tone(v):return ('#7de5aa' if dark else '#13814c') if v is not None and v>0 else ('#ff929f' if dark else '#c73243') if v is not None and v<0 else muted
    grad(0,0,W,292)
    # Decorative bars, not actual market series.
    for i in range(11):
        x=680+i*55; h=24+i*12; d.rectangle((x,256-h,x+21,256),fill='#267c59');d.line((x+10,248-h,x+10,267),fill='#65b585',width=2)
    d.arc((-220,226,1760,850),start=195,end=340,fill=gold,width=4)
    text(M,38,'TRẠM TÍN HIỆU | MIN CHỨNG KHOÁN','brand',gold);text(M,86,'Bản tin sáng','hero',white)
    rr(M,187,395,54,gold);text(M+16,200,f'{day:%d.%m.%Y} | {WEEK[day.weekday()]}','date','#193348')
    from morning_note_editions_v1j7 import state_of,public_label
    edition_state=state_of(status)
    label=public_label(status)
    if label:text(M+420,200,label,'date',gold)
    av=ROOT/'morning_note_assets'/'avatar.webp'
    if av.is_file():
        p=ImageOps.fit(Image.open(av).convert('RGB'),(204,204));mask=Image.new('L',p.size);ImageDraw.Draw(mask).ellipse((0,0,203,203),fill=255)
        d.ellipse((1169,26,1389,246),fill=gold);img.paste(p,(1177,34),mask)
    y=271
    for start,n in ((0,4),(4,3)):
        w=(W-2*M-(n-1)*GAP)//n
        for i,(code,label) in enumerate(LABELS[start:start+n]):
            x=M+i*(w+GAP);q=quotes.get(code,{})
            rr(x,y,w,116,panel,line);text(x+14,y+11,label,'label',muted)
            text(x+14,y+42,fmt(q.get('price')),'price');text(x+14,y+86,pct(q.get('change')),'change',tone(q.get('change')))
        y+=128
    y+=8
    def section(x,y,w,title,accent='#168b55'):
        d.rounded_rectangle((x,y+4,x+7,y+35),radius=3,fill=accent)
        text(x+16,y+3,title,'section',ink)
    def rich_lines(s,width,spans=None):
        # Measure in the actual font used for each word, including bold numbers.
        tokens=[]; pos=0
        if spans is not None:
            for part,bold in spans:tokens.extend((p,bold) for p in re.findall(r'\S+|\s+',part))
        else:
            for m in HIGHLIGHT.finditer(s):
                tokens.extend((p,False) for p in re.findall(r'\S+|\s+',s[pos:m.start()]))
                tokens.append((m.group(),True));pos=m.end()
            tokens.extend((p,False) for p in re.findall(r'\S+|\s+',s[pos:]))
        lines=[]; line=[]; used=0
        for word,bold in tokens:
            ff=f['body_bold' if bold else 'body']; ww=d.textlength(word,font=ff)
            if not line and word.isspace():continue
            if used+ww>width and line and not word.isspace():
                lines.append(line);line=[];used=0
            if word.isspace() and not line:continue
            if ww>width:
                # Long unbroken words must not overflow the card.
                for ch in word:
                    cw=d.textlength(ch,font=ff)
                    if used+cw>width and line:lines.append(line);line=[];used=0
                    line.append((ch,bold,cw));used+=cw
            else:
                line.append((word,bold,ww));used+=ww
        if line:lines.append(line)
        return lines
    def rich(x,y,s,width,fill=ink,bold_fill=ink):
        for line in rich_lines(s,width):
            xx=x
            for word,bold,ww in line:
                text(xx,y,word,'body_bold' if bold else 'body',bold_fill if bold else fill);xx+=ww
            y+=34
        return y
    def info(row):
        from morning_note_editor_v1h import title_without_ticker
        title=(str(row.get('symbol'))+' · ' if row.get('symbol') else '')+title_without_ticker(row)
        body=str(row.get('summary',''))
        # V1J10J3: only show a reused-story warning, never appended source/date metadata.
        if row.get('watch_reused'):body+=' · Đã cập nhật trước đó'
        return title,body
    def card_height(row,w):
        title,body=info(row)
        return 42+len(wrap(title,'title',w-40))*36+len(rich_lines(body,w-40))*34
    def card(x,y,w,row,h,accent='#168b55'):
        title,body=info(row)
        rr(x,y,w,h,panel,line);d.rounded_rectangle((x,y+4,x+6,y+h-4),radius=3,fill=accent)
        yy=block(x+20,y+15,title,'title',w-40);yy=rich(x+20,yy+4,body,w-40)
    empty={'title':'Chưa có tin phù hợp','summary':'Không tự tạo tin.'}
    cw=(W-2*M-GAP)//2
    columns=[groups.get('world') or [empty],groups.get('macro') or [empty]]
    heights=[[card_height(r,cw) for r in rows] for rows in columns]
    # Align corresponding rows rather than leaving a large gap under a column.
    for idx,(x,title,accent) in enumerate(((M,'Thế giới','#226b8b'),(M+cw+GAP,'Vĩ mô trong nước','#168b55'))):
        section(x,y,cw,title,accent)
    y+=47
    for i in range(max(map(len,columns))):
        h=max(heights[j][i] for j in range(2) if i<len(heights[j]))
        for j,accent in enumerate(('#226b8b','#168b55')):
            if i<len(columns[j]):card(M+j*(cw+GAP),y,cw,columns[j][i],h,accent)
        y+=h+10
    y+=12
    section(M,y,W-2*M,'Thị trường & doanh nghiệp');y+=48
    # One market narrative, no duplicated fact grid or repeated source notes.
    v=quotes.get('VNINDEX',{}); fx=M+440; fw=W-M-fx-20
    from morning_note_editor_v1d import market_narrative
    narrative=market_narrative(facts)
    bh=max(190,40+len(rich_lines(narrative,fw))*34)
    rr(M,y,W-2*M,bh,'#064c39',gold);text(M+18,y+14,'VN-Index · phiên '+(session.strftime('%d/%m/%Y') if hasattr(session,'strftime') else str(session or 'chưa có')),'label',white);text(M+18,y+49,fmt(v.get('price')),'big',gold);text(M+18,y+126,signed_points(v.get('points'))+' điểm ('+pct(v.get('change'))+')','change','#ffacb1' if (v.get('change') or 0)<0 else '#b4efc7')
    rich(fx,y+18,narrative,fw,white,gold)
    y+=bh+15
    from morning_note_opinion_format_v1j7 import paragraphs,TITLE
    if opinion.strip():
        paragraphs_rendered=[(head,rich_lines('',W-2*M-56,spans) or [[]]) for head,spans in paragraphs(opinion)]
        line_step=40; para_gap=5; head_gap=16
        oh=88+sum(len(lines)*line_step+para_gap+(head_gap if head and i else 0) for i,(head,lines) in enumerate(paragraphs_rendered))
        # Reserve the measured opinion height in addition to the normal canvas.
        # Existing news and footer stay below the opinion, never clipped by it.
        if oh>1400:
            expanded=Image.new('RGB',(W,img.height+oh),bg)
            expanded.paste(img,(0,0));img=expanded;d=ImageDraw.Draw(img)
        rr(M,y,W-2*M,oh,panel,gold);grad(M+2,y+2,W-2*M-4,52);text(M+24,y+8,TITLE,'section',gold)
        yy=y+66
        for i,(head,lines) in enumerate(paragraphs_rendered):
            if head and i:
                d.line((M+24,yy+2,W-M-24,yy+2),fill=line,width=1);yy+=head_gap
            for parts in lines:
                xx=M+28
                for word,bold,ww in parts:
                    text(xx,yy,word,'body_bold' if bold else 'body',('#8de0af' if dark else '#087652') if bold else ink);xx+=ww
                yy+=line_step
            yy+=para_gap
        y+=oh+16
    rows=groups.get('company',[])
    if rows:
        title,body=info(rows[0]); left=420; right=W-2*M-left-55
        metric=lead_kpi(rows[0]); left_title=rows[0].get('symbol') or 'Doanh nghiệp'
        # KPI already carries the headline's metric; the right column contains the body only.
        if metric:
            left_h=14+(len(wrap(left_title,'label',left))*(f['label'].size+8))+4+len(wrap(metric[0],'price',left))*(f['price'].size+8)+3+len(wrap(metric[1],'small',left))*(f['small'].size+8)+18
        else:left_h=38+len(wrap(title,'title',left))*36
        heading=lead_heading(rows[0]) if metric else ""
        heading_h=len(wrap(heading,'title',right))*36+4 if heading else 0
        lead_h=max(130,left_h,38+heading_h+len(rich_lines(body,right))*34)
        rr(M,y,W-2*M,lead_h,'#0a6148',gold)
        if metric:
            yy=block(M+18,y+14,left_title,'label',left,white)
            yy=block(M+18,yy+4,metric[0],'price',left,gold)
            block(M+18,yy+3,metric[1],'small',left,white)
        else:block(M+18,y+18,title,'title',left,white)
        ry=block(M+left+36,y+17,heading,'title',right,white)+4 if heading else y+17
        rich(M+left+36,ry,body,right,white,gold)
        y+=lead_h+12
        from morning_note_unified_v1j10j import card_batches, FLAG, START
        unified=day>=START or any(r.get(FLAG) for r in rows)
        batches=card_batches(rows)
        if batches and 'watch' in groups:
            section(M,y,W-2*M,'Tin doanh nghiệp đáng chú ý');y+=48
        for rest in batches:
            w=(W-2*M-2*GAP)//3 if unified else (W-2*M-(len(rest)-1)*GAP)//len(rest)
            h=max(card_height(r,w) for r in rest)
            for i,row in enumerate(rest):card(M+i*(w+GAP),y,w,row,h)
            y+=h+12
    else:
        h=card_height(empty,W-2*M);card(M,y,W-2*M,empty,h);y+=h+10
    from morning_note_watch_v1j8 import card_rows
    watch=[{**r,'watch_card':True} for r in card_rows(groups)]
    if watch:
        section(M,y,W-2*M,'Cổ phiếu theo dõi','#d1ae54');y+=48
        w=(W-2*M-2*GAP)//3;h=max(card_height(r,w) for r in watch)
        for i,row in enumerate(watch):card(M+i*(w+GAP),y,w,row,h,'#d1ae54')
        y+=h+12
    # Compact contact strip follows the selected theme; QR keeps its white quiet zone.
    notes=' '.join(x for x in (PUBLIC_SOURCE_LINE,draft_notice(status),('' if edition_state else public_cautions(day,quotes,session,facts))) if x)
    top=y; qr=qr_image(); right=W-M-(235 if qr is not None else 0)
    f['contact_name']=font(39,True); f['contact_role']=font(23,True)
    f['contact_phone']=font(23,True); f['contact_note']=font(17)
    # Use an available italic font for the tagline, without shipping a font.
    for ip in (Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'/'arialbi.ttf',Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf'),Path('/usr/share/fonts/truetype/liberation2/LiberationSans-BoldItalic.ttf')):
        if ip.exists(): f['contact_tag']=ImageFont.truetype(str(ip),23);break
    else:f['contact_tag']=font(23,True)
    navy='#f5d478' if dark else '#17365b'; teal='#7de5aa' if dark else '#087b72'; gray='#edf7f1' if dark else '#56616f'
    footer_bg='#10231e' if dark else '#ffffff'
    accent='#35b579' if dark else '#269b48'
    company_color='#ff929f' if dark else '#c52235'
    phone_bg='#28483d' if dark else '#edf3ef'
    phone_ink='#edf7f1' if dark else navy
    note_ink='#a6c3b5' if dark else '#707980'
    qr_border=accent if dark else navy
    qr_label='#285e47' if dark else navy
    nx=M+d.textlength(NAME,font=f['contact_name'])+24
    same=nx+d.textlength(TAGLINE,font=f['contact_tag'])<=right
    role=ROLE+' '; rx=M+d.textlength(role,font=f['contact_role'])
    role_same=rx+d.textlength(COMPANY,font=f['contact_role'])<=right
    note_lines=wrap(notes,'contact_note',right-M)
    height=max(234 if qr is not None else 0, 10+49+(30 if not same else 0)+32+(30 if not role_same else 0)+39+len(note_lines)*25+8)
    if top+height>img.height:raise ValueError('Bản tin quá dài để xuất ảnh')
    d.rectangle((0,top,W-1,top+height),fill=footer_bg)
    d.rectangle((0,top,W-1,top+5),fill=accent)
    y=top+10;text(M,y,NAME,'contact_name',navy)
    if same:text(nx,y+13,TAGLINE,'contact_tag',teal);y+=49
    else:y+=49;text(M,y,TAGLINE,'contact_tag',teal);y+=30
    if role_same:text(M,y,role,'contact_role',gray);text(rx,y,COMPANY,'contact_role',company_color);y+=32
    else:text(M,y,ROLE,'contact_role',gray);y+=30;text(M,y,COMPANY,'contact_role',company_color);y+=32
    pw=int(d.textlength(PHONE,font=f['contact_phone']))+30
    d.rounded_rectangle((M,y+1,M+pw,y+33),radius=16,fill=phone_bg)
    text(M+15,y+3,PHONE,'contact_phone',phone_ink);y+=39
    for ln in note_lines:text(M,y,ln,'contact_note',note_ink);y+=25
    if qr is not None:
        q=ImageOps.contain(qr,(200,200),method=Image.Resampling.NEAREST)
        qx=W-M-214; qy=top+(height-222)//2
        d.rounded_rectangle((qx,qy,qx+214,qy+214),radius=9,fill='white',outline=qr_border,width=3)
        img.paste(q,(qx+(214-q.width)//2,qy+(214-q.height)//2))
        label='Quét Zalo'; lw=int(d.textlength(label,font=f['contact_note']))+22; lx=qx+(214-lw)//2
        d.rounded_rectangle((lx,qy+204,lx+lw,qy+227),radius=10,fill=qr_label)
        text(lx+11,qy+204,label,'contact_note','white')
    return img.crop((0,0,W,top+height))


def export(day,quotes,session,facts,groups,status,dark=False,opinion=''):
    image=make_image(day,quotes,session,facts,groups,status,dark=dark,opinion=opinion);png=BytesIO();pdf=BytesIO()
    image.save(png,format='PNG',optimize=True);image.save(pdf,format='PDF',resolution=150.0)
    return png.getvalue(),pdf.getvalue()


def share_text(day,quotes,session,facts,groups,status,opinion=''):
    from morning_note_v1 import LABELS,fmt,pct
    from morning_note_unified_v1j10j import public_for_export
    groups=public_for_export(groups,day)
    lines=[f'TRẠM TÍN HIỆU | MIN CHỨNG KHOÁN — BẢN TIN SÁNG {day:%d/%m/%Y}',f'Phiên Việt Nam: {session or "chưa có"}']
    for code,label in LABELS:
        q=quotes.get(code,{});lines.append(f'{label}: {fmt(q.get("price"))} ({pct(q.get("change"))})')
    from morning_note_editor_v1d import market_narrative
    lines.append(market_narrative(facts))
    from morning_note_opinion_v1j6 import clean
    from morning_note_opinion_format_v1j7 import TITLE
    if clean(opinion):lines.extend(['\n'+TITLE,clean(opinion)])
    for k,title in [('world','THẾ GIỚI'),('macro','VĨ MÔ TRONG NƯỚC'),('company','DOANH NGHIỆP')]:
        lines.append('\n'+title)
        for row in groups.get(k,[]):
            lines.append(f'• {row.get("title", "")} — {row.get("summary", "")}'+(' · Đã cập nhật trước đó' if row.get('watch_reused') else ''))
    from morning_note_watch_v1j8 import card_rows
    if watch:=card_rows(groups):
        lines.append('\nCỔ PHIẾU THEO DÕI')
        lines.extend(f'• {r["symbol"]}: {r["title"]} — {r["summary"]}'+(' · Đã cập nhật trước đó' if r.get('watch_reused') and not r.get('missing') else '') for r in watch)
    from morning_note_editions_v1j7 import state_of
    return '\n'.join(lines+[NAME+' · '+TAGLINE,ROLE+' '+COMPANY,PHONE,draft_notice(status),('' if state_of(status) else public_cautions(day,quotes,session,facts)),PUBLIC_SOURCE_LINE]).strip()
