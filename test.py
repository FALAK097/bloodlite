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
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.set_default_timeout(8000)
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda m: errors.append(str(m)))
    requests = []
    page.on("request", lambda r: requests.append(r.url))
    page.goto(url)
    page.wait_for_selector("#demo:enabled")
    assert len(page.workers) == 1
    # New layout: no preview badge, sidebar search, rail or mobile search button.
    assert "Preview" not in page.inner_text("header")
    assert "local only" in page.inner_text("#start")
    assert "16 MiB" not in page.inner_text("body")
    assert page.locator("#search").count() == 0
    assert page.locator("#mobileFind").count() == 0
    assert page.locator(".rail").count() == 0
    assert page.locator("header .brand .icon, header .brand svg").count() >= 1
    github = page.locator("#github")
    assert github.get_attribute("href") == "https://github.com/FALAK097/bloodlite"
    assert "noopener" in (github.get_attribute("rel") or "")
    assert github.locator("svg").count() == 1
    credit = page.locator(".made-by a")
    assert credit.get_attribute("href") == "https://morrowoodstudio.dev"
    assert "noopener" in (credit.get_attribute("rel") or "")
    assert "nofollow" not in (credit.get_attribute("rel") or "")
    probe = page.workers[0]
    requests.clear()
    page.context.set_offline(True)
    click = page.click
    click("#demo")
    assert page.workers == [probe]
    page.wait_for_selector('#file:has-text("Bookshop.db")')
    click("#objects >> text=orders")
    click("#filter")
    # Custom dropdowns replace native OS controls while keeping native selects synced.
    assert page.locator("#filters .select-trigger").count() == 2
    click('.select-wrap[data-for="op"] .select-trigger')
    page.wait_for_selector(".select-menu")
    page.wait_for_function("document.querySelectorAll('.select-option').length === 8")
    assert page.locator(".select-option").count() == 8
    assert page.locator("#filters .select-option.selected").count() == 1
    page.keyboard.press("Escape")
    assert page.locator(".select-menu").count() == 0
    assert page.locator("#filters").evaluate("d => d.open")
    page.fill("#value", "1042")
    click("#apply")
    page.wait_for_selector("tbody tr:only-child")
    page.dblclick('td:text-is("17")')
    assert page.locator("#record .close use").count() == 1
    assert page.locator("#record .close").inner_text() == ""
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
    # Close confirmation: session work requires an explicit second click.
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
    click("#sidebarToggle")
    assert page.locator("#sidebar").is_hidden()
    assert page.locator("#sidebarToggle").get_attribute("aria-expanded") == "false"
    click("#sidebarToggle")
    assert page.locator("#sidebar").is_visible()
    assert page.locator("#sidebarToggle").get_attribute("aria-expanded") == "true"
    click("#columns")
    page.locator(".choice input").last.uncheck()
    assert page.locator(".check-box .icon").count() >= 2
    page.keyboard.press("Escape")
    assert page.locator("thead th").count() == 2
    # Command palette reaches every action; full-page views preserve grid state.
    page.keyboard.press("Control+k")
    page.wait_for_selector(".palette-input")
    assert "Search tables, commands and actions" in page.get_attribute(
        ".palette-input", "placeholder"
    )
    groups_text = page.inner_text(".palette-groups").lower()
    for group in ("actions", "tables", "tools", "queries"):
        assert group in groups_text
    page.fill(".palette-input", "other objects")
    assert page.locator(".palette-item.active").count() == 1
    assert "Other objects" in page.inner_text(".palette-item.active")
    page.keyboard.press("Enter")
    page.wait_for_selector("#pageView .object-card")
    assert "orders_by_customer" in page.inner_text("#pageView")
    assert page.locator("#pageView .badge").first.inner_text().lower() == "index"
    assert page.locator("#pageView").is_visible()
    page.keyboard.press("Escape")
    assert page.locator("#pageView").is_hidden()
    assert page.locator("#grid tbody tr").count() > 0
    assert page.locator("thead th").count() == 2
    # Schema map opens as a full page through the palette search.
    click("#commands")
    page.wait_for_selector(".palette-input")
    page.fill(".palette-input", "schema map")
    page.keyboard.press("Enter")
    page.wait_for_selector("#pageView .entity")
    assert "customer_id" in page.inner_text("#pageView .board")
    page.keyboard.press("Escape")
    assert page.locator("#pageView").is_hidden()
    click("#file")
    click("text=Close database")
    assert "Mira Shah" not in page.content()
    assert "synthetic.db" not in page.content()
    assert page.evaluate("localStorage.getItem('bloodlite.workspace') === null")
    assert page.evaluate("sessionStorage.length") == 0
    assert page.evaluate("Object.keys(localStorage).every(k => k === 'bloodlite.theme')")
    page.wait_for_function("() => new Promise(resolve => { const q = indexedDB.open('bloodlite-local'); q.onsuccess = () => { const g = q.result.transaction('kv').objectStore('kv').get('snapshot'); g.onsuccess = () => resolve(!g.result) } })")
    page.set_viewport_size({"width": 375, "height": 812})
    # Default is dark; toggling cycles light -> auto -> dark and persists.
    assert page.locator("#chrome .dark").count() == 1
    click("#chrome button:first-child")
    assert page.locator("#chrome .light").count() == 1
    assert page.evaluate("localStorage.getItem('bloodlite.theme')") == "light"
    click("#chrome button:first-child")
    assert page.locator("#chrome .auto").count() == 1
    click("#chrome button:first-child")
    assert page.locator("#chrome .dark").count() == 1
    assert page.locator("#chrome .help .icon").count() == 1
    click("#demo")
    page.wait_for_selector("tbody tr")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    # Compact command trigger, drawer navigation and no native search input.
    assert page.locator("#commands").is_visible()
    click("#browse")
    assert page.locator("#drawer").is_visible()
    assert page.locator("#drawer #search").count() == 0
    page.keyboard.press("Escape")
    click("#commands")
    page.wait_for_selector(".palette-input")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.keyboard.press("Escape")
    # Clicking outside any open dialog (backdrop) dismisses it.
    click("#chrome .help")
    page.wait_for_selector("#modal[open]")
    page.mouse.click(10, 10)
    assert page.locator("#modal").evaluate("d=>!d.open")
    click("#filter")
    page.wait_for_selector("#filters[open]")
    page.mouse.click(10, 10)
    assert page.locator("#filters").evaluate("d=>!d.open")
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
