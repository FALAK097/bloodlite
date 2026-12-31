"""Synthetic, loopback Chromium measurements. Never run against user snapshots."""

import time
import sqlite3
import statistics
import hashlib
import gzip
import subprocess
import json
import os
from serve import Handler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
from playwright.sync_api import sync_playwright


def dataset(mib):
    db = sqlite3.connect(":memory:")
    db.executescript(
        """
        CREATE TABLE items(id INTEGER PRIMARY KEY, name TEXT, day TEXT, note TEXT, payload BLOB);
        CREATE TABLE wide(id INTEGER PRIMARY KEY,"""
        + ",".join(f"c{i} TEXT" for i in range(40))
        + """);
        INSERT INTO wide(id) VALUES(1);
    """
    )
    if mib == 100:
        db.executescript("""CREATE TABLE narrow(id INTEGER PRIMARY KEY, n INT);
        WITH RECURSIVE seq(i) AS (VALUES(1) UNION ALL SELECT i+1 FROM seq WHERE i<1000000)
        INSERT INTO narrow SELECT i,i%73 FROM seq;""")
    i = 1
    while db.execute("pragma page_count").fetchone()[0] < mib * 256 - 8:
        db.executemany(
            "insert into items values(?,?,?,?,zeroblob(?))",
            [
                (
                    j,
                    "Book " + str(j % 19),
                    "2025-02-01",
                    None if j % 2 else "Gift wrap",
                    j % 401,
                )
                for j in range(i, i + 100)
            ],
        )
        i += 100
    db.commit()
    return db.serialize()


if __name__ == "__main__":

    class Quiet(Handler):
        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Quiet)
    Thread(target=server.serve_forever, daemon=True).start()
    data = dataset(5)
    assert len(data) <= 5242880
    files = [
        f.read_bytes()
        for f in Path("dist").rglob("*")
        if f.is_file() and f.name != "_headers"
    ]
    report = dict(
        commit=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        raw=sum(map(len, files)),
        gzip=sum(len(gzip.compress(f)) for f in files),
        snapshot=len(data),
        sha256=hashlib.sha256(data).hexdigest(),
        sqlite=sqlite3.sqlite_version,
    )
    timings = {name: [] for name in ["startup", "open", "lookup", "close"]}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=os.environ.get("CHROMIUM", "/usr/bin/chromium"), args=["--no-sandbox"]
        )
        report["chromium"] = browser.version
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.set_default_timeout(7000)
        for _ in range(30):
            page.goto("http://127.0.0.1:%d/" % server.server_port)
            page.wait_for_selector("#open:enabled")
            timings["startup"].append(page.evaluate("performance.now()"))
        page.set_input_files(
            "#picker",
            dict(name="benchmark.db", mimeType="application/octet-stream", buffer=data),
        )
        page.wait_for_selector("tbody tr:nth-child(100)")
        page.click("#file")
        page.click("text=Close database")
        # Keep the source File only in test harness memory. Start the timer at dispatch.
        page.evaluate(
            """() => {window.testFile=null;document.querySelector('#picker').addEventListener('change',e=>window.testFile=e.target.files[0],{capture:true,once:true})}"""
        )
        page.set_input_files(
            "#picker",
            dict(name="benchmark.db", mimeType="application/octet-stream", buffer=data),
        )
        page.wait_for_selector("tbody tr:nth-child(100)")
        page.click("#file")
        page.click("text=Close database")
        for i in range(30):
            values = page.evaluate("""async () => {
              const $=s=>document.querySelector(s), frame=()=>new Promise(requestAnimationFrame)
              async function until(test){
                const end=performance.now()+6000
                while (!test()){if(performance.now()>end)throw Error(document.body.innerText.slice(-250));await frame()}
                await frame();await frame()
                return performance.now()
              }
              const dt=new DataTransfer();dt.items.add(window.testFile)
              $('#picker').files=dt.files
              const t=performance.now()
              $('#picker').dispatchEvent(new Event('change'))
              const a=await until(()=>$('tbody tr:nth-child(100)'))
              $('#filter').click();$('#value').value='1042'
              const b=performance.now()
              $('#apply').click()
              const c=await until(()=>$('tbody tr:only-child td:nth-child(2)')?.textContent==='1042')
              $('#file').click()
              const d=performance.now()
              $('#content button:last-child').click()
              const e=await until(()=>!$('#start').hidden)
              return [a-t,c-b,e-d]
            }""")
            for name, value in zip(["open", "lookup", "close"], values):
                timings[name].append(value)
        timings["sort_cancel"] = []
        for _ in range(30):
            page.evaluate("""() => {
              const dt=new DataTransfer();dt.items.add(window.testFile)
              document.querySelector('#picker').files=dt.files
              document.querySelector('#picker').dispatchEvent(new Event('change'))
            }""")
            page.wait_for_selector("tbody tr:nth-child(100)")
            worker = page.workers[-1]
            page.evaluate("""async () => {
                document.querySelector("th:nth-child(3) button").click()
                await new Promise(r=>setTimeout(r,1))
                if(document.querySelector('#activity').hidden) throw Error('Sort already ended')
            }""")
            with worker.expect_event("close", timeout=6000):
                start = time.monotonic()
                page.evaluate("document.querySelector('#cancel').click()")
            timings["sort_cancel"].append((time.monotonic() - start) * 1000)
            page.keyboard.press("Escape")
        browser.close()
    server.shutdown()
    report["ms"] = {
        k: dict(
            median=round(statistics.median(v), 2),
            p95=round(sorted(v)[28], 2),
            samples=[round(x, 2) for x in v],
        )
        for k, v in timings.items()
    }
    Path("benchmark.json").write_text(json.dumps(report, indent=2) + "\n")
    for k, v in report["ms"].items():
        print(k, v["median"], v["p95"])
