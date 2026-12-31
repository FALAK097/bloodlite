import os
from serve import Handler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
from fixture import sample
import json
import sys


class Quiet(Handler):
    def log_message(self, *args):
        pass


server = ThreadingHTTPServer(("127.0.0.1", 0), Quiet)
Thread(target=server.serve_forever, daemon=True).start()
url = "http://127.0.0.1:%d/" % server.server_port
with sync_playwright() as pw:
    browser = pw.chromium.launch(
        executable_path=os.environ.get("CHROMIUM", "/usr/bin/chromium"), args=["--no-sandbox"]
    )
    page = browser.new_page()
    page.set_default_timeout(3500)
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda m: errors.append(str(m)))
    requests = []
    page.on("request", lambda r: requests.append(r.url))
    page.goto(url)
    page.wait_for_selector("#demo:enabled")
    assert len(page.workers) == 1
    probe = page.workers[0]
    requests.clear()
    page.context.set_offline(True)
    click = page.click
    click("#demo")
    assert page.workers == [probe]
    click("#objects >> text=orders")
    click("#filter")
    page.fill("#value", "1042")
    click("#apply")
    page.wait_for_selector("tbody tr:only-child")
    page.dblclick('td:text-is("17")')
    click("text=View related record")
    page.wait_for_selector("#related >> text=Mira Shah")
    for _ in range(2):
        page.keyboard.press("Escape")
    assert page.locator(":focus").inner_text() == "17"
    click("#structure")
    assert "REFERENCES" in page.inner_text("#ddl")
    click("#sql")
    click("#run")
    page.wait_for_selector('td:text-is("3749")')
    click("#export")
    with page.expect_download() as download:
        click('button:text-is("Typed JSON")')
    assert json.loads(download.value.path().read_bytes())["rows"][0][2] == {
        "integer": "3749"
    }
    click("#file")
    click("text=Close database")
    if page.locator('#content button:text-is("Close database")').count():
        click('#content button:text-is("Close database")')
    page.set_input_files(
        "#picker",
        dict(name="synthetic.db", mimeType="application/octet-stream", buffer=sample()),
    )
    page.wait_for_selector('td:text-is("Alex Chen")')
    assert probe not in page.workers
    assert len(requests) == 1 and all(r.startswith("blob:" + url) for r in requests), (
        requests
    )
    print(browser.version, "offline flow passed")
    click("#columns")
    page.locator(".choice input").last.uncheck()
    page.keyboard.press("Escape")
    assert page.locator("thead th").count() == 2
    click("#schema")
    page.wait_for_selector("#content >> text=orders_by_customer")
    page.keyboard.press("Escape")
    click("#file")
    click("text=Close database")
    assert "Mira Shah" not in page.content()
    assert "synthetic.db" not in page.content()
    assert page.evaluate("localStorage.length+sessionStorage.length") == 0
    page.set_viewport_size({"width": 375, "height": 812})
    click("#chrome button:first-child")
    assert page.locator("#chrome .dark").count() == 1
    click("#demo")
    page.wait_for_selector("tbody tr")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    click("#file")
    click("text=Close database")
    page.set_input_files(
        "#picker",
        dict(name="broken.db", mimeType="application/octet-stream", buffer=b"bad"),
    )
    page.wait_for_selector("text=This file is not a readable SQLite 3 snapshot.")
    page.keyboard.press("Escape")
    click("#demo")
    page.wait_for_selector("tbody tr")
    print("Layout, metadata, teardown and recovery passed")
    assert not errors, errors
    assert all(r.startswith("blob:" + url) for r in requests)
    page.context.set_offline(False)
    click("#file")
    click("text=Close database")
    click("#demo")
    page.wait_for_selector("tbody tr")
    assert len(page.workers) == 1
    click("#browse")
    live = page.workers[0]
    # Test-only CPU load in the live worker blocks its event loop for five seconds.
    live.evaluate(
        """() => {setTimeout(()=>{const end=performance.now()+5000; while(performance.now()<end){}},0)}"""
    )
    click("#objects >> text=orders")
    import time

    with live.expect_event("close", timeout=7000):
        start = time.monotonic()
        page.eval_on_selector("#cancel", "el=>el.click()")
    elapsed = (time.monotonic() - start) * 1000
    if elapsed >= 250:
        print("T08 synthetic cancellation exceeds 250 ms")
    page.keyboard.press("Escape")
    click("#demo")
    page.wait_for_selector("td:text-is('Mira Shah')")
    assert all(r.startswith("blob:" + url) for r in requests)
    assert not errors, errors
    print(f"Busy worker disposed in {elapsed:.1f} ms. Clean reopen passed.")
    browser.close()
server.shutdown()

if "--release" in sys.argv:
    assert elapsed < 250, elapsed
