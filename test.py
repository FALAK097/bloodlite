from serve import Handler,ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
from fixture import sample
from pathlib import Path
import json

class Quiet(Handler):
    def log_message(self,*args): pass

server=ThreadingHTTPServer(('127.0.0.1',0),Quiet)
Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:%d/'%server.server_port
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page()
    page.set_default_timeout(3500)
    page.on('console',lambda m:print(m.text[:180]))
    page.on('pageerror',lambda m:print(str(m)[:180]))
    requests=[]
    page.on('request',lambda r:requests.append(r.url))
    page.goto(url)
    page.wait_for_selector('#demo:enabled')
    requests.clear()
    page.context.set_offline(True)
    click=page.click
    click('#demo')
    click('#objects >> text=orders')
    click('#filter')
    page.fill('#value','1042')
    click('#apply')
    page.wait_for_selector('tbody tr:only-child')
    page.dblclick('td:text-is("17")')
    click('text=View related record')
    page.wait_for_selector('#related >> text=Mira Shah')
    for _ in range(2):page.keyboard.press('Escape')
    assert page.locator(':focus').inner_text()=='17'
    click('#structure')
    assert 'REFERENCES' in page.inner_text('#ddl')
    click('#sql')
    click('#run')
    page.wait_for_selector('td:text-is("3749")')
    click('#export')
    with page.expect_download() as download:click('button:text-is("Typed JSON")')
    assert json.loads(download.value.path().read_bytes())['rows'][0][2]=={'integer':'3749'}
    click('#file')
    click('text=Close database')
    page.set_input_files('#picker',dict(name='synthetic.db',mimeType='application/octet-stream',buffer=sample()))
    page.wait_for_selector('td:text-is("Alex Chen")')
    assert len(requests)==2 and all(r.startswith("blob:"+url) for r in requests),requests
    print(browser.version,'offline flow passed')
    browser.close()
server.shutdown()
