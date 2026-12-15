"""Exercise the actual sortable HTML table in a sandboxed srcdoc iframe."""
import ast
import html
import json
import os
import unicodedata
from pathlib import Path
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
source=ast.parse((root/'stock_tabs.py').read_text(encoding='utf-8-sig'))
page_template=next(ast.literal_eval(n.value) for n in source.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_TABLE_HTML' for t in n.targets))
cols=[['Hạng','num0'],['Mã CK','txt'],['Vốn hóa (tỷ)','cap'],['Điểm /100','num1'],['Giá','num2'],['GTGD TB20 (tỷ, ước tính)','num1']]
rows=[[1,'IDC',[15000,False],90,35,25],[2,'VPL',[20000,True],80,100,50],[None,'ZZZ',None,None,10,None]]
body=page_template.replace('__COLS__',json.dumps(cols,ensure_ascii=False)).replace('__ROWS__',json.dumps(rows,ensure_ascii=False)).replace('__PX_COLORS__','{}').replace('__H__','500').replace('__RESEARCH_LINKS__','true')
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,executable_path=os.environ.get('CHROMIUM_BIN') or None,args=['--no-sandbox'])
    ctx=browser.new_context()
    def serve(route):
        # Playwright encodes string bodies as UTF-8, but without an explicit
        # charset Chromium may decode a text/html navigation as Windows-1252.
        if 'min3155_code=' in route.request.url:
            document='<h1>Chart page</h1>'
        else:
            iframe_doc='<!doctype html><html><head><meta charset="utf-8"></head><body>'+body+'</body></html>'
            document='<iframe sandbox="allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox" srcdoc="'+html.escape(iframe_doc,quote=True)+'"></iframe>'
        document='<!doctype html><html><head><meta charset="utf-8"></head><body>'+document+'</body></html>'
        route.fulfill(status=200,content_type='text/html; charset=utf-8',body=document.encode('utf-8'))
    ctx.route('http://127.0.0.1:8765/**',serve)
    page=ctx.new_page();page.goto('http://127.0.0.1:8765/co-phieu?min3155_filter=saved')
    assert page.evaluate('document.characterSet').upper()=='UTF-8'
    table=page.frame_locator('iframe')
    table.locator('tbody tr').first.wait_for();assert table.locator('tbody tr').count()==3
    assert table.get_by_role('link',name='IDC',exact=True).get_attribute('href')=='?min3155_code=IDC'
    assert table.locator('html').evaluate('el => el.ownerDocument.characterSet').upper()=='UTF-8'
    # inner_text is a rendering-dependent value; read the visible header's
    # own text nodes, excluding the separately rendered sort icon.
    header=table.locator('thead th').last
    assert header.is_visible(), 'GTGD header is not visible'
    assert header.get_attribute('title')==cols[-1][0], (header.get_attribute('title'),cols[-1][0])
    label=header.evaluate("el => Array.from(el.childNodes).filter(n => n.nodeType === Node.TEXT_NODE).map(n => n.textContent).join('')")
    actual=' '.join(unicodedata.normalize('NFC',label).split())
    expected='GTGD TB20* (tỷ)'
    assert actual==expected, {'label':label,'expected':expected,'inner_text':header.inner_text(),'html':header.evaluate('el => el.outerHTML')}
    assert header.locator('span.ar').count()==1, 'Missing sort icon'
    assert '20.000*' in table.locator('tbody').inner_text()
    table.locator('th').nth(2).click();assert table.locator('tbody tr').first.locator('td').nth(1).inner_text()=='IDC'
    table.locator('th').nth(2).click();assert table.locator('tbody tr').first.locator('td').nth(1).inner_text()=='VPL'
    assert table.locator('tbody tr').last.locator('td').nth(1).inner_text()=='ZZZ'
    with page.expect_popup() as popup: table.get_by_role('link',name='IDC',exact=True).click()
    new=popup.value;new.wait_for_load_state();assert new.url=='http://127.0.0.1:8765/co-phieu?min3155_code=IDC',new.url
    assert page.url=='http://127.0.0.1:8765/co-phieu?min3155_filter=saved'
    browser.close()
print('PASS: sandbox iframe, ticker new tab, original bookmark, numeric cap sort, compact headers')
