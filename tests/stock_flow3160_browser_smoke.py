"""Browser DOM regression: signed money, missing/zero, numeric sort and link target."""
import ast,html,json,os
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
source=ast.parse((root/'stock_tabs.py').read_text(encoding='utf-8-sig'))
page_template=next(ast.literal_eval(n.value) for n in source.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_TABLE_HTML' for t in n.targets))
cols=[['Hạng','num0'],['Mã CK','txt'],['NN 20P (tỷ)','signed']]
rows=[[1,'AAA',1000.25],[2,'BBB',-9.5],[None,'CCC',None],[None,'DDD',0]]
body='<meta charset="utf-8">'+page_template.replace('__COLS__',json.dumps(cols,ensure_ascii=False)).replace('__ROWS__',json.dumps(rows,ensure_ascii=False)).replace('__PX_COLORS__','{}').replace('__H__','400').replace('__RESEARCH_LINKS__','true')
with sync_playwright() as p:
    opts={'headless':True,'args':['--no-sandbox']}
    if os.environ.get('MIN_CHROMIUM_PATH'):opts['executable_path']=os.environ['MIN_CHROMIUM_PATH']
    browser=p.chromium.launch(**opts);page=browser.new_page()
    page.set_content('<iframe sandbox="allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox" srcdoc="'+html.escape(body,quote=True)+'"></iframe>')
    t=page.frame_locator('iframe');t.locator('tbody tr').first.wait_for(timeout=5000)
    cells=t.locator('tbody tr td:nth-child(3)');assert cells.all_inner_texts()==['+1.000,25','-9,50','—','0,00'],cells.all_inner_texts()
    assert cells.nth(0).get_attribute('class')=='pos';assert cells.nth(1).get_attribute('class')=='neg';assert cells.nth(2).get_attribute('class')=='na'
    t.locator('th').last.click();assert t.locator('tbody tr td:nth-child(2)').all_inner_texts()==['BBB','DDD','AAA','CCC']
    t.locator('th').last.click();assert t.locator('tbody tr td:nth-child(2)').all_inner_texts()==['AAA','DDD','BBB','CCC']
    link=t.get_by_role('link',name='AAA',exact=True);assert link.get_attribute('href')=='?min3155_code=AAA';assert link.get_attribute('target')=='_blank'
    browser.close()
print('PASS: signed net cash, zero/missing, sort, stock-link DOM')
