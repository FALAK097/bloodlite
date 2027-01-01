"""Offline end-to-end tests. Only synthetic, disposable inputs."""

from pathlib import Path
import csv
import io
import json
import sqlite3
import tempfile
from threading import Thread
from playwright.sync_api import sync_playwright
import os
from serve import Handler, ThreadingHTTPServer

server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
Thread(target=server.serve_forever, daemon=True).start()
with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
    browser = pw.chromium.launch(
        executable_path=os.environ.get("CHROMIUM", "/usr/bin/chromium")
    )
    p = browser.new_page(viewport={"width": 1440, "height": 900})
    errors = []
    p.set_default_timeout(10000)
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.goto(f"http://127.0.0.1:{server.server_port}/")
    p.wait_for_selector("#open:enabled")
    p.context.set_offline(True)
    requests = []
    p.context.on(
        "request",
        lambda req: requests.append(req.url)
        if not req.url.startswith("blob:")
        else None,
    )
    click = p.click
    wait = p.wait_for_selector

    def escape():
        p.keyboard.press("Escape")

    def palette(query):
        click("#commands")
        wait(".palette-input")
        p.fill(".palette-input", query)
        assert p.locator(".palette-item.active").count() == 1
        p.keyboard.press("Enter")

    click("#demo")
    wait("tbody tr")
    click("#sql")
    p.fill("#query", "DELETE FROM orders")
    click("#run")
    wait("#modal[open]")
    escape()
    p.fill(
        "#query", "WITH items AS (SELECT * FROM orders) SELECT count(*) AS n FROM items"
    )
    p.press("#query", "Control+Enter")
    wait('td:text-is("3")')
    click("#history")
    assert "DELETE" not in p.inner_text("#content")
    escape()
    click("#builder")
    click('button:text-is("Add condition")')
    p.fill("#content input", "17")
    click('button:text-is("Open in SQL")')
    click("#run")
    wait('td:text-is("Mira Shah")')
    click("#explore")
    wait("meter", state="attached")
    escape()
    # Schema map is a full-page view opened through the command palette.
    palette("schema map")
    wait("#pageView .board .entity")
    assert "customer_id" in p.inner_text("#pageView .board")
    assert "PK marks a primary key" in p.inner_text("#pageView .page-note")
    p.fill("#pageContent .search-input", "customer_id")
    assert p.locator("#pageView .entity:visible").count() == 1
    p.fill("#pageContent .search-input", "")
    click("#pageView .entity-name >> text=customers")
    wait("#pageView", state="hidden")
    assert p.inner_text("#title") == "customers"
    wait("tbody tr")
    palette("count rows")
    wait("text=Exact count · 2 rows")
    # Search all is a full-page view with its own input and result actions.
    palette("search all")
    wait("#pageContent .search-input")
    p.fill("#pageContent .search-input", "Gift wrap")
    p.press("#pageContent .search-input", "Enter")
    wait("#pageContent .matches button")
    click("#pageContent .matches button")
    wait('td:text-is("Gift wrap")')
    # Database info, comparison and row comparison all live in full-page views.
    palette("database info")
    wait("#pageView .stat-card")
    assert "16 MiB" not in p.inner_text("#pageView")
    click('button:text-is("Compare snapshot…")')
    wait("#pageContent .file-picker")
    p.set_input_files("#pageContent input", Path("bookshop.db").absolute())
    wait("text=1 differences")
    assert "records" in p.inner_text("#pageContent")
    click('button:text-is("Compare rows")')
    wait("text=0 record changes")
    escape()
    assert p.locator("#pageView").is_visible()
    assert "Database info" in p.inner_text("#pageTitle")
    escape()
    assert p.locator("#pageView").is_hidden()
    click("#file")
    click('button:text-is("Close database")')
    wait('button:text-is("Keep open")')
    assert p.evaluate("document.activeElement.textContent") == "Keep open"
    click('#content button:text-is("Close database")')
    assert not p.input_value("#query")
    db = Path(tmp) / "synthetic.db"
    con = sqlite3.connect(db)
    con.execute("create table data(id integer primary key, payload text, image blob, score real)")
    con.executemany(
        "insert into data values(?,?,?,?)",
        ((i, '{"key":true}', bytes([255, 0]), 1.5) for i in range(1, 256)),
    )
    con.commit()
    con.close()
    p.set_input_files("#picker", db)
    wait("tbody tr:nth-child(100)")
    click("#columns")
    click('button:text-is("Use virtual rows")')
    assert p.locator("tbody tr").count() < 100
    p.evaluate("document.querySelector('#grid').scrollTop=5000")
    wait('tbody tr[data-index="99"]')
    click("#next")
    wait('tbody tr[data-index="0"] td:nth-child(2):text-is("101")')
    p.dblclick('tbody td:nth-child(2):text-is("101")')
    wait("text=JSON preview")
    wait("text=Download bytes")
    escape()
    click("#sql")
    p.fill("#query", "SELECT id FROM data ORDER BY id LIMIT 155")
    click("#run")
    wait('td:text-is("100")')
    click("#next")
    wait('td:text-is("155")')
    assert p.locator("tbody tr").count() == 55
    # Custom query-tab dropdown stays synchronized with the native select.
    click('.select-wrap[data-for="drafts"] .select-trigger')
    wait(".select-menu")
    assert p.locator(".select-menu .select-option.selected").count() == 1
    p.keyboard.press("Escape")
    click("#export")
    with p.expect_download() as event:
        click('button:text-is("CSV")')
    assert len(event.value.path().read_text().splitlines()) == 156
    p.fill("#query", "SELECT id, score, image FROM data WHERE id = 1")
    click("#run")
    wait('td:text-is("1.5")')
    click("#export")
    with p.expect_download() as event:
        click('button:text-is("Typed JSON")')
    exported = json.loads(event.value.path().read_text())
    assert exported["rows"][0][1] == {"real": "1.5"}, exported
    assert exported["rows"][0][2] == {"base64": "/wA="}, exported
    # Selected-row exports require a cell range and preserve schema order/types.
    p.fill(
        "#query",
        "SELECT id, payload, score, image FROM data ORDER BY id LIMIT 3",
    )
    click("#run")
    wait('tbody tr:nth-child(3) td:text-is("3")')
    click("#export")
    assert p.locator(
        '#content button:text-is("Selected rows · CSV")'
    ).is_disabled()
    escape()
    click('tbody tr:nth-child(1) td:nth-child(2)')
    click('tbody tr:nth-child(2) td:nth-child(3)', modifiers=["Shift"])
    click("#export")
    assert p.locator(
        '#content button:text-is("Selected rows · CSV")'
    ).is_enabled()
    with p.expect_download() as event:
        click('button:text-is("Selected rows · CSV")')
    selected_csv = list(csv.reader(io.StringIO(event.value.path().read_text())))
    assert selected_csv[0] == ["id", "payload", "score", "image"], selected_csv
    assert len(selected_csv) == 3, selected_csv
    assert selected_csv[1] == ["1", '{"key":true}', "1.5", "base64:/wA="]
    assert selected_csv[2][0] == "2"
    click('tbody tr:nth-child(1) td:nth-child(2)')
    click('tbody tr:nth-child(3) td:nth-child(4)', modifiers=["Shift"])
    with p.expect_download() as event:
        palette("export selected rows as typed json")
    selected_json = json.loads(event.value.path().read_text())
    assert selected_json["cols"] == ["id", "payload", "score", "image"]
    assert len(selected_json["rows"]) == 3
    assert selected_json["rows"][0] == [
        {"integer": "1"},
        {"text": '{"key":true}'},
        {"real": "1.5"},
        {"base64": "/wA="},
    ], selected_json["rows"][0]
    # SQL editor gutter, cursor position, bracket matching and indentation.
    click("#sql")
    p.fill("#query", "SELECT (1 + (2)) FROM data")
    assert p.get_attribute("#query", "maxlength") == "8192"
    assert p.locator("#gutter .gutter-line").count() == 1
    p.evaluate(
        """() => {
        const q = document.getElementById('query')
        q.focus()
        q.setSelectionRange(8, 8)
        q.dispatchEvent(new Event('select'))
      }"""
    )
    assert p.locator("#highlight .bracket").count() == 2
    assert "Ln 1, Col 9" in p.inner_text("#editorPos")
    p.evaluate(
        """() => {
        const q = document.getElementById('query')
        q.setSelectionRange(0, 0)
        q.dispatchEvent(new Event('select'))
      }"""
    )
    assert "Ln 1, Col 1" in p.inner_text("#editorPos")
    p.fill("#query", "SELECT '(1)' FROM data")
    p.evaluate(
        """() => {
        const q = document.getElementById('query')
        q.setSelectionRange(8, 8)
        q.dispatchEvent(new Event('select'))
      }"""
    )
    assert p.locator("#highlight .bracket").count() == 0
    p.fill("#query", "SELECT 1\nFROM data")
    assert p.locator("#gutter .gutter-line").count() == 2
    p.evaluate(
        """() => {
        const q = document.getElementById('query')
        q.focus()
        q.setSelectionRange(0, q.value.length)
      }"""
    )
    p.keyboard.press("Tab")
    assert p.input_value("#query") == "  SELECT 1\n  FROM data"
    p.keyboard.press("Shift+Tab")
    assert p.input_value("#query") == "SELECT 1\nFROM data"
    p.fill("#query", "SEL")
    p.evaluate(
        """() => {
        const q = document.getElementById('query')
        q.focus()
        q.setSelectionRange(3, 3)
      }"""
    )
    p.keyboard.press("Tab")
    assert p.input_value("#query") == "SELECT"
    p.fill("#query", "  SELECT 1")
    p.evaluate(
        """() => {
        const q = document.getElementById('query')
        q.focus()
        q.setSelectionRange(q.value.length, q.value.length)
      }"""
    )
    p.keyboard.press("Enter")
    assert p.input_value("#query") == "  SELECT 1\n  "
    assert not requests, requests
    assert not errors, errors
    browser.close()
server.shutdown()
print("Offline workspace checks passed")
