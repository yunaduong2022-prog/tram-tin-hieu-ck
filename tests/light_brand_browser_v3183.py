from playwright.sync_api import sync_playwright,expect
from stock_compact_v3021 import chart_header
from stock_research_premium_v3172 import css as premium_css
from emerald_research_v3179 import css
from min_light_design_v3174 import LIGHT_CSS
import os
GRAD='linear-gradient(105deg, rgb(21, 53, 116) 0%, rgb(8, 109, 122) 52%, rgb(0, 132, 71) 100%)'
with sync_playwright() as p:
    options={'args':['--no-sandbox']}
    if os.environ.get('MIN_CHROMIUM'):options['executable_path']=os.environ['MIN_CHROMIUM']
    browser=p.chromium.launch(**options)
    for dark in (True,False):
        for width in (1280,390):
            page=browser.new_page(viewport={'width':width,'height':850})
            for state,color,expected in [('up','#00804B','rgb(181, 255, 218)'),('down','#F23645','rgb(255, 208, 210)'),('flat','#95600F','rgb(255, 228, 163)'),('ceiling','#D946EF','rgb(249, 201, 255)'),('floor','#22D3EE','rgb(181, 245, 255)'),('unknown','#8B95A5','rgb(229, 241, 244)')]:
                header=chart_header('PHR','CTCP Cao su Phước Hòa',[{'label':'Giá','value':'28,15','px_color':color,'px_chg':state},{'label':'Vol vs MA10','value':'0.7x'}],'<b style="color:#101820">TRẠM TÍN HIỆU</b> <span style="color:#6B7686">|</span> <b style="color:#E8C47C">MIN TRADING</b>',f'<span style="color:#8B95A5">1D</span><span style="color:{color}">OHLC</span>','<span style="color:#F5A623">MA20(D)</span> <b style="color:#101820">27,76</b>')
                score='<div class="mvs-side"><div class="mvs-item"><span class="mvs-score">52</span><span class="mvs-badge" title="Hạng C" style="background:#62490e;color:#ffe08a">C</span><div class="mvs-bar"><div class="mvs-fill" style="width:52%"></div></div></div></div>'
                page.set_content('<style>'+('' if dark else LIGHT_CSS)+'</style>'+premium_css(dark)+css(dark)+'<div class="stApp"><div class="phr-research" id="phr-snapshot-top">'+header+'</div>'+score+'</div>')
                hero=page.locator('.min322-head')
                if dark:
                    assert hero.evaluate('(el)=>getComputedStyle(el).backgroundImage')!=GRAD
                    expect(page.locator('.min322-price')).to_have_css('color', 'rgb('+', '.join(str(int(color[i:i+2],16)) for i in (1,3,5))+')')
                else:
                    expect(hero).to_have_css('background-image',GRAD)
                    expect(page.locator('.min322-brand>b').first).to_have_css('color','rgb(255, 255, 255)')
                    expect(page.locator('.min322-brand>b').last).to_have_css('color','rgb(255, 228, 163)')
                    expect(page.locator('.min322-price')).to_have_css('color',expected)
                    expect(page.locator('.min322-id .min322-note')).to_have_css('color',expected)
                    expect(page.locator('.min322-note span').last).to_have_css('color',expected)
                    expect(page.locator('.min322-ma b')).to_have_css('color','rgb(255, 255, 255)')
                    expect(page.locator('.mvs-score')).to_have_css('color','rgb(20, 36, 61)')
                    expect(page.locator('.mvs-badge')).to_have_css('background-color','rgb(255, 240, 207)')
                    expect(page.locator('.mvs-fill')).to_have_css('background-color','rgb(172, 121, 0)')
            page.close()
            print('PASS', 'dark' if dark else 'light',width, 'six price states')
    browser.close()
