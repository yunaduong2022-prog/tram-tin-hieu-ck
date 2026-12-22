from playwright.sync_api import sync_playwright,expect
from stock_sector_strength_v3189 import render_html,select_rows,PERIODS
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,args=['--no-sandbox']);page=browser.new_page()
    for dark in (False,True):
        for period in PERIODS:
            rows,cur,n=select_rows([{'Mã':c,f'RS {period}':v,'RS20':1+v/100,'RS60':9.876,'FA':'78 A','Điểm kỹ thuật':4,'Giá':28.15 if c=='PHR' else 35.2 if c=='DRI' else None,'% phiên':v} for c,v in [('HRC',6),('DRI',4),('PHR',-2)]],'PHR',period,5)
            page.set_viewport_size({'width':1440,'height':900});page.set_content(render_html(rows,cur,n,3,'PHR','Cao su',period,'2026-12-18',dark,'VN-Index',openable=['DRI']))
            expect(page.locator('.vme')).to_have_count(1);expect(page.locator('.v3189 tbody tr')).to_have_count(3);expect(page.locator('a[href="?min3155_code=DRI"]')).to_have_count(1)
            expect(page.locator('.v3189 thead th')).to_have_text(['Hạng','Mã CP','Giá','% phiên','Vốn hóa (tỷ)','FA','Score KT¹','RS20','RS '+PERIODS[period]+' (đpt)','Vol/MA20','Xu hướng','Trạng thái'])
            expect(page.locator('.v3189 tbody td')).to_have_count(36)
            expect(page.locator('.v3189')).not_to_contain_text('9,88')
            expect(page.locator('.v3189')).not_to_contain_text('RS20/60')
            expect(page.locator('.v3189 tbody tr td:first-child')).to_have_text(['1','2','3'])
            expect(page.locator('.v3189 .vprice')).to_have_text(['—','35,20','28,15'])
            expect(page.locator('.v3189 .vbar b')).to_have_text(['HRC','DRI','PHR'])
            panels=page.locator('.vgrid > .vp');a,b=panels.nth(0).bounding_box(),panels.nth(1).bounding_box();assert b['x']>a['x'] and abs(a['y']-b['y'])<2
            page.set_viewport_size({'width':390,'height':844});a,b=panels.nth(0).bounding_box(),panels.nth(1).bounding_box();assert b['y']>a['y'] and abs(a['x']-b['x'])<2
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
    browser.close()
print('PASS: actual sector strength HTML, 4 periods, 2 themes, desktop/mobile, stock link.')
