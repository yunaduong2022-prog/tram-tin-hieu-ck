"""Portrait share card using the same snapshot, no external graphics/font downloads."""
from io import BytesIO
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
import os
import re
import unicodedata
from morning_note_editor_v1h import display_groups,source_line,public_cautions,draft_notice,lead_kpi,lead_heading
from morning_note_editor_v1c import HIGHLIGHT


def make_image(day,quotes,session,facts,groups,status):
    from morning_note_v1 import ROOT,LABELS,WEEK,fmt,pct
    groups=display_groups(groups)
    W=1440; M=40; GAP=18
    def font(size,bold=False):
        win=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'/('arialbd.ttf' if bold else 'arial.ttf')
        linux=Path('/usr/share/fonts/truetype/dejavu')/('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')
        for path in (win,linux):
            if path.exists():return ImageFont.truetype(str(path),size)
        return ImageFont.truetype('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf',size)
    f={k:font(s,b) for k,s,b in [('brand',25,True),('hero',72,True),('date',25,True),('label',22,True),('price',40,True),('change',23,True),('section',30,True),('title',28,True),('body',26,False),('body_bold',26,True),('small',19,False),('big',61,True)]}
    img=Image.new('RGB',(W,7000),'#edf3f0'); d=ImageDraw.Draw(img)
    ink='#193348'; muted='#52645f'; gold='#f7d978'; white='#ffffff'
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
    def tone(v):return '#13814c' if v is not None and v>0 else '#c73243' if v is not None and v<0 else muted
    grad(0,0,W,292)
    # Decorative bars, not actual market series.
    for i in range(11):
        x=680+i*55; h=24+i*12; d.rectangle((x,256-h,x+21,256),fill='#267c59');d.line((x+10,248-h,x+10,267),fill='#65b585',width=2)
    d.arc((-220,226,1760,850),start=195,end=340,fill=gold,width=4)
    text(M,38,'TRẠM TÍN HIỆU | MIN CHỨNG KHOÁN','brand',gold);text(M,86,'Bản tin sáng','hero',white)
    rr(M,187,395,54,gold);text(M+16,200,f'{day:%d.%m.%Y} | {WEEK[day.weekday()]}','date')
    av=ROOT/'morning_note_assets'/'avatar.webp'
    if av.is_file():
        p=ImageOps.fit(Image.open(av).convert('RGB'),(204,204));mask=Image.new('L',p.size);ImageDraw.Draw(mask).ellipse((0,0,203,203),fill=255)
        d.ellipse((1169,26,1389,246),fill=gold);img.paste(p,(1177,34),mask)
    y=271
    for start,n in ((0,4),(4,3)):
        w=(W-2*M-(n-1)*GAP)//n
        for i,(code,label) in enumerate(LABELS[start:start+n]):
            x=M+i*(w+GAP);q=quotes.get(code,{})
            rr(x,y,w,116,white,'#d8e6de');text(x+14,y+11,label,'label',muted)
            text(x+14,y+42,fmt(q.get('price')),'price');text(x+14,y+86,pct(q.get('change')),'change',tone(q.get('change')))
        y+=128
    y+=8
    def section(x,y,w,title,accent='#168b55'):
        d.rounded_rectangle((x,y+4,x+7,y+35),radius=3,fill=accent)
        text(x+16,y+3,title,'section',ink)
    def rich_lines(s,width):
        # Measure in the actual font used for each word, including bold numbers.
        tokens=[]; pos=0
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
        title=(str(row.get('symbol'))+' · ' if row.get('symbol') else '')+str(row.get('title',''))
        body=str(row.get('summary',''))
        return title,body
    def card_height(row,w):
        title,body=info(row)
        return 42+len(wrap(title,'title',w-40))*36+len(rich_lines(body,w-40))*34
    def card(x,y,w,row,h,accent='#168b55'):
        title,body=info(row)
        rr(x,y,w,h,white,'#d8e6de');d.rounded_rectangle((x,y+4,x+6,y+h-4),radius=3,fill=accent)
        yy=block(x+20,y+15,title,'title',w-40);yy=rich(x+20,yy+4,body,w-40)
    empty={'title':'Chưa có tin phù hợp','summary':'Không tự tạo tin.'}
    cw=(W-2*M-GAP)//2
    columns=[groups.get('world') or [empty],groups.get('macro') or [empty]]
    heights=[[card_height(r,cw) for r in rows] for rows in columns]
    totals=[sum(h)+10*(len(h)-1) for h in heights];target=max(totals)
    for idx,(x,title,accent) in enumerate(((M,'Thế giới','#226b8b'),(M+cw+GAP,'Vĩ mô trong nước','#168b55'))):
        section(x,y,cw,title,accent); yy=y+47
        # Align bottom edges without huge internal whitespace on sparse feeds.
        pad=min(12,(target-totals[idx])//len(columns[idx]))
        for row,h in zip(columns[idx],heights[idx]):
            card(x,yy,cw,row,h+pad,accent);yy+=h+pad+10
    y+=47+target+22
    section(M,y,W-2*M,'Thị trường & doanh nghiệp');y+=48
    # One market narrative, no duplicated fact grid or repeated source notes.
    v=quotes.get('VNINDEX',{}); fx=M+440; fw=W-M-fx-20
    from morning_note_editor_v1d import market_narrative
    narrative=market_narrative(facts)
    bh=max(190,40+len(rich_lines(narrative,fw))*34)
    rr(M,y,W-2*M,bh,'#064c39',gold);text(M+18,y+14,'VN-Index · phiên '+(session.strftime('%d/%m/%Y') if hasattr(session,'strftime') else str(session or 'chưa có')),'label',white);text(M+18,y+49,fmt(v.get('price')),'big',gold);text(M+18,y+126,fmt(v.get('points'))+' điểm ('+pct(v.get('change'))+')','change','#ffacb1' if (v.get('change') or 0)<0 else '#b4efc7')
    rich(fx,y+18,narrative,fw,white,gold)
    y+=bh+15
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
        rest=rows[1:4]
        if rest:
            w=(W-2*M-2*GAP)//3; h=max(card_height(r,w) for r in rest)
            for i,row in enumerate(rest):card(M+i*(w+GAP),y,w,row,h)
            y+=h+12
    else:
        h=card_height(empty,W-2*M);card(M,y,W-2*M,empty,h);y+=h+10
    # Content-sized portrait export, no artificial gap above the footer.
    foot_lines=[('TRẠM TÍN HIỆU | MIN CHỨNG KHOÁN','label',ink),('Phân tích thực chiến • Quản trị rủi ro • Đồng hành cùng nhà đầu tư','small',ink),(draft_notice(status),'small',muted)]
    warning=public_cautions(day,quotes,session,facts)
    if warning:foot_lines.append((warning,'small',muted))
    foot_lines.append((source_line(quotes,facts,groups),'small',muted))
    d.line((M,y,W-M,y),fill='#cba54b',width=2);y+=14
    for value,key,color in foot_lines:y=block(M,y,value,key,W-2*M,color)
    if y+24>img.height:raise ValueError('Bản tin quá dài để xuất ảnh')
    return img.crop((0,0,W,y+24))


def export(day,quotes,session,facts,groups,status):
    image=make_image(day,quotes,session,facts,groups,status);png=BytesIO();pdf=BytesIO()
    image.save(png,format='PNG',optimize=True);image.save(pdf,format='PDF',resolution=150.0)
    return png.getvalue(),pdf.getvalue()


def share_text(day,quotes,session,facts,groups,status):
    from morning_note_v1 import LABELS,fmt,pct
    groups=display_groups(groups)
    lines=[f'TRẠM TÍN HIỆU | MIN CHỨNG KHOÁN — BẢN TIN SÁNG {day:%d/%m/%Y}',f'Phiên Việt Nam: {session or "chưa có"}']
    for code,label in LABELS:
        q=quotes.get(code,{});lines.append(f'{label}: {fmt(q.get("price"))} ({pct(q.get("change"))})')
    from morning_note_editor_v1d import market_narrative
    lines.append(market_narrative(facts))
    for k,title in [('world','THẾ GIỚI'),('macro','VĨ MÔ TRONG NƯỚC'),('company','DOANH NGHIỆP')]:
        lines.append('\n'+title)
        for row in groups.get(k,[]):lines.append(f'• {row.get("title", "")} — {row.get("summary", "")}')
    return '\n'.join(lines+[draft_notice(status),public_cautions(day,quotes,session,facts),source_line(quotes,facts,groups)]).strip()
