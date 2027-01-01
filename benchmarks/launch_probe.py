"""Reproducible launch probe for the local loopback build and the deployed site.

Only synthetic fixtures are created (in a temporary directory). No product code
is modified. Run from the repository root after copying the gitignored
engine.wasm / chrome.wasm / patcher.js into place and generating bookshop.db if
needed for test.py.

    CHROMIUM=/path/to/chrome python benchmarks/launch_probe.py \
        --out benchmarks/launch-2027-01-01.json

Use --targets local or --targets prod to run a subset. Network access is needed
for the prod target and the HTTP load test.
"""

import argparse
import gzip
import hashlib
import json
import os
import platform
import random
import shutil
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Thread

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PROD = "https://bloodlite.morrowoodstudio.dev/"
HOST = "bloodlite.morrowoodstudio.dev"
DEFAULT_CHROME = (
    "/Users/falakgala/Library/Caches/ms-playwright/chromium-1259/chrome-mac-arm64/"
    "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
)
CHROME = os.environ.get("CHROMIUM", DEFAULT_CHROME)


def stats(values):
    if not values:
        return None
    ordered = sorted(values)
    n = len(ordered)

    def pct(p):
        return ordered[max(0, min(n - 1, int(-(-p * n // 1)) - 1))]

    return {
        "n": n,
        "min": round(ordered[0], 2),
        "max": round(ordered[-1], 2),
        "mean": round(statistics.fmean(ordered), 2),
        "median": round(statistics.median(ordered), 2),
        "p95": round(pct(0.95), 2),
        "p99": round(pct(0.99), 2),
        "samples": [round(v, 2) for v in values],
    }


def digest_dir(path):
    files = []
    total_raw = total_gzip = 0
    for f in sorted(Path(path).resolve().rglob("*")):
        if not f.is_file() or f.name == "_headers":
            continue
        data = f.read_bytes()
        gz = len(gzip.compress(data, compresslevel=9, mtime=0))
        total_raw += len(data)
        total_gzip += gz
        files.append(
            {
                "path": str(f.relative_to(ROOT)),
                "raw": len(data),
                "gzip": gz,
                "sha256": hashlib.sha256(data).hexdigest(),
            }
        )
    return {"files": files, "raw": total_raw, "gzip": total_gzip}


def resolve_prod():
    try:
        out = subprocess.check_output(
            ["dig", "@1.1.1.1", "+short", HOST], text=True, timeout=10
        ).strip().splitlines()
        ips = [x for x in out if x and ":" not in x]
        return ips[0] if ips else None
    except Exception:
        return None


def launch_browser(pw, ip=None):
    args = [
        "--no-sandbox",
        "--disable-dev-shm-usage",
        "--enable-precise-memory-info",
    ]
    if ip:
        args += [
            f"--host-resolver-rules=MAP {HOST} {ip}",
            "--disable-quic",
            "--disable-ipv6",
        ]
    return pw.chromium.launch(executable_path=CHROME, args=args)


def perf_snapshot(page):
    return page.evaluate(
        """() => {
        const nav = performance.getEntriesByType('navigation')[0]
        const paint = performance.getEntriesByType('paint')
        const res = performance.getEntriesByType('resource')
        const fcp = paint.find(p => p.name === 'first-contentful-paint')
        const sum = k => (nav?.[k] || 0) + res.reduce((a, r) => a + (r[k] || 0), 0)
        return {
          ready: performance.now(),
          fcp: fcp ? fcp.startTime : null,
          transfer: sum('transferSize'),
          encoded: sum('encodedBodySize'),
          decoded: sum('decodedBodySize'),
          requests: 1 + res.length,
          resources: res.map(r => ({
            name: r.name,
            transfer: r.transferSize,
            encoded: r.encodedBodySize,
            decoded: r.decodedBodySize,
            duration: r.duration,
          })),
        }
    }"""
    )


def startup_series(browser, url, samples, warm=False):
    result = []
    for i in range(samples):
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()
        page.set_default_timeout(12000)
        try:
            if warm:
                page.goto(url, wait_until="commit")
                page.wait_for_selector("#open:enabled")
                page.reload(wait_until="commit")
            else:
                page.goto(url, wait_until="commit")
            page.wait_for_selector("#open:enabled")
            snap = perf_snapshot(page)
            snap["i"] = i
            result.append(snap)
        finally:
            context.close()
    return result


def summary_startup(rows):
    return {
        "ready": stats([r["ready"] for r in rows]),
        "fcp": stats([r["fcp"] for r in rows if r["fcp"] is not None]),
        "transfer": stats([r["transfer"] for r in rows]),
        "requests": stats([r["requests"] for r in rows]),
        "sample_resources": rows[-1]["resources"] if rows else [],
    }


PS_SCRIPT = """import subprocess, os
rows = subprocess.check_output(['ps', '-axo', 'pid=,ppid=,rss=,comm='], text=True).splitlines()
procs = {}
for line in rows:
    parts = line.strip().split(None, 3)
    if len(parts) < 4:
        continue
    pid, ppid, rss, comm = int(parts[0]), int(parts[1]), int(parts[2]), parts[3]
    procs[pid] = (ppid, rss, comm)
children = {}
for pid, (ppid, rss, comm) in procs.items():
    children.setdefault(ppid, []).append(pid)
root = os.getppid()
seen = []
stack = [root]
while stack:
    p = stack.pop()
    if p in seen:
        continue
    seen.append(p)
    stack.extend(children.get(p, []))
total = 0
browser = 0
count = 0
bcount = 0
for p in seen:
    if p not in procs or p == root:
        continue
    rss, comm = procs[p][1], procs[p][2]
    total += rss
    count += 1
    if 'Chrome' in comm or 'chrome' in comm or 'Chromium' in comm:
        browser += rss
        bcount += 1
print(total, browser, count, bcount)
"""


def process_memory(root_pid):
    """Sum RSS (bytes) for descendants of root_pid, split into browser processes."""
    try:
        out = subprocess.check_output(
            [
                sys.executable,
                "-c",
                PS_SCRIPT.replace("os.getppid()", str(root_pid)),
            ],
            text=True,
            timeout=5,
        ).strip().split()
        total, browser, count, bcount = map(int, out)
        return {
            "descendants_rss": total * 1024,
            "browser_rss": browser * 1024,
            "descendant_processes": count,
            "browser_processes": bcount,
        }
    except Exception as e:
        return {"error": str(e)}


def page_memory(page):
    return page.evaluate(
        """() => ({
          jsHeapUsed: performance.memory ? performance.memory.usedJSHeapSize : null,
          jsHeapTotal: performance.memory ? performance.memory.totalJSHeapSize : null,
          jsHeapLimit: performance.memory ? performance.memory.jsHeapSizeLimit : null,
          domNodes: document.getElementsByTagName('*').length,
        })"""
    )


def make_wide_db():
    db = sqlite3.connect(":memory:")
    cols = ",".join(f"c{i} TEXT" for i in range(100))
    db.execute(f"CREATE TABLE wide(id INTEGER PRIMARY KEY,{cols})")
    marks = ",".join("?" for _ in range(101))
    rows = [
        (r, *[f"r{r}c{c} " + "x" * 20 for c in range(100)])
        for r in range(1, 101)
    ]
    db.executemany(f"INSERT INTO wide VALUES({marks})", rows)
    db.commit()
    data = db.serialize()
    db.close()
    return data


def run_local(browser, args, fixtures, result):
    url = fixtures["url"]
    print("[local] startup fresh/warm", flush=True)
    fresh = startup_series(browser, url, args.samples_local, warm=False)
    warm = startup_series(browser, url, args.samples_local, warm=True)
    result["local"]["startup"] = {
        "fresh": summary_startup(fresh),
        "warm": summary_startup(warm),
    }

    print("[local] core functional timings", flush=True)
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    page = context.new_page()
    page.set_default_timeout(12000)
    console_errors = []
    page.on(
        "console",
        lambda m: console_errors.append(m.text) if m.type == "error" else None,
    )
    page.on("pageerror", lambda e: console_errors.append(str(e)))
    page.goto(url, wait_until="commit")
    page.wait_for_selector("#open:enabled")
    core = {}

    def js_open_demo():
        return page.evaluate(
            """async () => {
            const frame = () => new Promise(requestAnimationFrame)
            const until = async (test, limit=8000) => {
              const end = performance.now() + limit
              while (!test()) {
                if (performance.now() > end) throw Error('timeout')
                await frame()
              }
              await frame(); await frame()
            }
            const t = performance.now()
            document.querySelector('#demo').click()
            await until(() => document.querySelectorAll('tbody tr').length > 0)
            return {
              ms: performance.now() - t,
              title: document.querySelector('#title').textContent,
              rows: document.querySelectorAll('tbody tr').length,
              workers: window.__workers = 1,
            }
        }"""
        )

    core["demo_open"] = js_open_demo()
    core["workers_after_demo"] = len(page.workers)
    core["demo_first_row"] = page.inner_text("tbody tr:first-child")

    # Records table first rows
    core["records_first_rows"] = page.evaluate(
        """async () => {
        const frame = () => new Promise(requestAnimationFrame)
        const until = async (test, limit=8000) => {
          const end = performance.now() + limit
          while (!test()) { if (performance.now() > end) throw Error('timeout'); await frame() }
          await frame(); await frame()
        }
        const t = performance.now()
        const btn = [...document.querySelectorAll('#objects button')]
          .find(b => b.textContent.trim() === 'records')
        btn.click()
        await until(() => document.querySelector('#title').textContent === 'records' &&
          document.querySelectorAll('tbody tr').length > 0)
        return {
          ms: performance.now() - t,
          rows: document.querySelectorAll('tbody tr').length,
          status: document.querySelector('#status').textContent,
          first: document.querySelector('tbody tr').textContent.trim(),
        }
    }"""
    )

    def js_filter(table, field, value, wait_text):
        return page.evaluate(
            """async ({table, field, value, waitText}) => {
            const frame = () => new Promise(requestAnimationFrame)
            const until = async (test, limit=8000) => {
              const end = performance.now() + limit
              while (!test()) { if (performance.now() > end) throw Error('timeout'); await frame() }
              await frame(); await frame()
            }
            const btn = [...document.querySelectorAll('#objects button')]
              .find(b => b.textContent.trim() === table)
            btn.click()
            await until(() => document.querySelector('#title').textContent === table &&
              document.querySelectorAll('tbody tr').length > 0)
            const t = performance.now()
            document.querySelector('#filter').click()
            await until(() => document.querySelector('#filters').open)
            const f = document.querySelector('#field')
            f.value = field; f.dispatchEvent(new Event('change', {bubbles:true}))
            const v = document.querySelector('#value')
            v.value = value; v.dispatchEvent(new Event('input', {bubbles:true}))
            const tApply = performance.now()
            document.querySelector('#apply').click()
            await until(() => [...document.querySelectorAll('tbody td')]
              .some(td => td.textContent === waitText))
            const rows = document.querySelectorAll('tbody tr').length
            const first = document.querySelector('tbody tr')?.textContent.trim()
            return {
              total_ms: performance.now() - t,
              apply_ms: performance.now() - tApply,
              rows, first,
              status: document.querySelector('#status').textContent,
            }
        }""",
            {"table": table, "field": field, "value": value, "waitText": wait_text},
        )

    core["filter_order_1042"] = js_filter("orders", "id", "1042", "1042")
    core["lookup_records_500000"] = js_filter("records", "id", "500000", "500000")

    core["sql_count_records"] = page.evaluate(
        """async () => {
        const frame = () => new Promise(requestAnimationFrame)
        const until = async (test, limit=15000) => {
          const end = performance.now() + limit
          while (!test()) { if (performance.now() > end) throw Error('timeout'); await frame() }
          await frame(); await frame()
        }
        document.querySelector('#sql').click()
        const q = document.querySelector('#query')
        q.value = 'SELECT COUNT(*) AS n FROM records'
        q.dispatchEvent(new Event('input', {bubbles:true}))
        const t = performance.now()
        document.querySelector('#run').click()
        await until(() => [...document.querySelectorAll('tbody td')]
          .some(td => td.textContent === '1000000'))
        return {
          ms: performance.now() - t,
          first: document.querySelector('tbody tr')?.textContent.trim(),
          status: document.querySelector('#status').textContent,
        }
    }"""
    )

    # Sidebar collapse / expand
    core["sidebar"] = page.evaluate(
        """async () => {
        const frame = () => new Promise(requestAnimationFrame)
        const t = performance.now()
        document.querySelector('#sidebarToggle').click()
        while (getComputedStyle(document.querySelector('#sidebar')).display !== 'none')
          await frame()
        await frame(); await frame()
        const collapse = performance.now() - t
        const t2 = performance.now()
        document.querySelector('#sidebarToggle').click()
        while (getComputedStyle(document.querySelector('#sidebar')).display === 'none')
          await frame()
        await frame(); await frame()
        return {
          collapse_ms: collapse,
          expand_ms: performance.now() - t2,
          collapsed: document.querySelector('#sidebarToggle').getAttribute('aria-expanded'),
        }
    }"""
    )
    # restore expanded for later state
    if page.get_attribute("#sidebarToggle", "aria-expanded") == "false":
        page.click("#sidebarToggle")

    core["command_palette"] = page.evaluate(
        """async () => {
        const frame = () => new Promise(requestAnimationFrame)
        const until = async (test, limit=4000) => {
          const end = performance.now() + limit
          while (!test()) { if (performance.now() > end) throw Error('timeout'); await frame() }
          await frame(); await frame()
        }
        const t = performance.now()
        document.querySelector('#commands').click()
        await until(() => document.querySelector('.palette-input'))
        const ms = performance.now() - t
        const placeholder = document.querySelector('.palette-input').placeholder
        return {ms, placeholder}
    }"""
    )
    page.keyboard.press("Escape")
    page.wait_for_function("!document.querySelector('#modal').open")

    # Second synthetic DB + switcher
    page.evaluate("document.querySelector('#data').click()")
    page.wait_for_selector("#title")
    t_switch = time.monotonic()
    page.once("dialog", lambda d: d.accept())
    page.set_input_files(
        "#picker",
        dict(
            name="synthetic.db",
            mimeType="application/octet-stream",
            buffer=fixtures["sample"],
        ),
    )
    page.wait_for_selector('#file:has-text("synthetic.db")')
    page.wait_for_selector("tbody tr")
    open_second_ms = (time.monotonic() - t_switch) * 1000
    workers_after_second = len(page.workers)
    switch_dialogs = []
    page.on("dialog", lambda d: (switch_dialogs.append(d.message), d.accept()))
    page.click("#file")
    page.wait_for_selector(".db-switcher")
    labels = page.locator(".db-switch-row").all_inner_texts()
    row = page.locator('.db-switch-row:has-text("Bookshop.db")')
    row_found = row.count() > 0
    t_switch = time.monotonic()
    row.first.click()
    page.wait_for_selector('#file:has-text("Bookshop.db")')
    page.wait_for_selector("tbody tr")
    switch_ms = (time.monotonic() - t_switch) * 1000
    switch = {
        "ms": round(switch_ms, 2),
        "rowFound": row_found,
        "labels": labels,
        "title": page.inner_text("#title"),
        "file": page.inner_text("#file").strip(),
        "dialogs": switch_dialogs,
        "open_second_ms": round(open_second_ms, 2),
        "workers_after_second": workers_after_second,
        "workers_after_switch": len(page.workers),
    }
    core["db_switcher"] = switch

    result["local"]["core"] = core
    result["local"]["core_console_errors"] = console_errors
    context.close()

    print("[local] persistence restore", flush=True)
    persist = {}
    # Dark + demo snapshot + workspace
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    page = context.new_page()
    page.set_default_timeout(12000)
    page.goto(url, wait_until="commit")
    page.wait_for_selector("#open:enabled")
    page.evaluate(
        """() => {
        const root = () => document.querySelector('#chrome').firstElementChild
        for (let i = 0; i < 4 && !root()?.classList.contains('dark'); i++)
          document.querySelector('#chrome button:first-child').click()
    }"""
    )
    theme = page.evaluate("localStorage.getItem('bloodlite.theme')")
    page.click("#demo")
    page.wait_for_selector("tbody tr")
    page.evaluate(
        """async () => {
        const frame = () => new Promise(requestAnimationFrame)
        const until = async (test, limit=8000) => {
          const end = performance.now() + limit
          while (!test()) { if (performance.now() > end) throw Error('timeout'); await frame() }
          await frame(); await frame()
        }
        const btn = [...document.querySelectorAll('#objects button')]
          .find(b => b.textContent.trim() === 'records')
        btn.click()
        await until(() => document.querySelector('#title').textContent === 'records' &&
          document.querySelectorAll('tbody tr').length > 0)
        document.querySelector('#filter').click()
        await until(() => document.querySelector('#filters').open)
        const f = document.querySelector('#field'); f.value='id'
        f.dispatchEvent(new Event('change', {bubbles:true}))
        const v = document.querySelector('#value'); v.value='500000'
        v.dispatchEvent(new Event('input', {bubbles:true}))
        document.querySelector('#apply').click()
        await until(() => document.querySelector('tbody tr:only-child td:nth-child(2)')?.textContent === '500000')
    }"""
    )
    page.click("#sidebarToggle")
    page.wait_for_timeout(350)
    stored = page.evaluate(
        """async () => {
        const workspace = JSON.parse(localStorage.getItem('bloodlite.workspace') || 'null')
        const rec = await new Promise(resolve => {
          const q = indexedDB.open('bloodlite-local')
          q.onsuccess = () => {
            const db = q.result
            const g = db.transaction('kv').objectStore('kv').get('snapshot')
            g.onsuccess = () => resolve(g.result || null)
            g.onerror = () => resolve(null)
          }
          q.onerror = () => resolve(null)
        })
        return {theme: localStorage.getItem('bloodlite.theme'),
          workspace: workspace ? {table: workspace.currentTable, tab: workspace.tab,
            sidebarCollapsed: workspace.sidebarCollapsed} : null,
          snapshot: rec ? {demo: !!rec.demo, name: rec.name, size: rec.size} : null}
    }"""
    )
    t0 = time.monotonic()
    page.reload(wait_until="commit")
    page.wait_for_selector(
        "#chrome .dark",
        timeout=12000,
    )
    page.wait_for_function(
        """() => document.querySelector('#title')?.textContent === 'records' &&
          document.querySelector('tbody tr:only-child td:nth-child(2)')?.textContent === '500000' &&
          getComputedStyle(document.querySelector('#sidebar')).display === 'none'""",
        timeout=12000,
    )
    dark_restore_wall = (time.monotonic() - t0) * 1000
    dark_perf = perf_snapshot(page)
    dark_state = page.evaluate(
        """() => ({
          theme: document.querySelector('#chrome').firstElementChild.className,
          storedTheme: localStorage.getItem('bloodlite.theme'),
          title: document.querySelector('#title').textContent,
          row: document.querySelector('tbody tr:only-child td:nth-child(2)')?.textContent,
          sidebarExpanded: document.querySelector('#sidebarToggle').getAttribute('aria-expanded'),
          file: document.querySelector('#file').textContent.trim(),
          workers: 1,
        })"""
    )
    dark_state["workers"] = len(page.workers)
    persist["dark_demo"] = {
        "stored_before_reload": stored,
        "restore_wall_ms": round(dark_restore_wall, 2),
        "restore_ready_perf_ms": round(dark_perf["ready"], 2),
        "transfer": dark_perf["transfer"],
        "state": dark_state,
    }
    context.close()

    # Light + synthetic snapshot + workspace
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    page = context.new_page()
    page.set_default_timeout(12000)
    page.goto(url, wait_until="commit")
    page.wait_for_selector("#open:enabled")
    page.evaluate(
        """() => {
        const root = () => document.querySelector('#chrome').firstElementChild
        for (let i = 0; i < 4 && !root()?.classList.contains('light'); i++)
          document.querySelector('#chrome button:first-child').click()
    }"""
    )
    theme = page.evaluate("localStorage.getItem('bloodlite.theme')")
    page.set_input_files(
        "#picker",
        dict(
            name="synthetic.db",
            mimeType="application/octet-stream",
            buffer=fixtures["sample"],
        ),
    )
    page.wait_for_selector('#file:has-text("synthetic.db")')
    page.wait_for_selector("tbody tr")
    page.evaluate(
        """async () => {
        const frame = () => new Promise(requestAnimationFrame)
        const until = async (test, limit=8000) => {
          const end = performance.now() + limit
          while (!test()) { if (performance.now() > end) throw Error('timeout'); await frame() }
          await frame(); await frame()
        }
        const btn = [...document.querySelectorAll('#objects button')]
          .find(b => b.textContent.trim() === 'orders')
        btn.click()
        await until(() => document.querySelector('#title').textContent === 'orders' &&
          document.querySelectorAll('tbody tr').length > 0)
        document.querySelector('#filter').click()
        await until(() => document.querySelector('#filters').open)
        const f = document.querySelector('#field'); f.value='id'
        f.dispatchEvent(new Event('change', {bubbles:true}))
        const v = document.querySelector('#value'); v.value='1042'
        v.dispatchEvent(new Event('input', {bubbles:true}))
        document.querySelector('#apply').click()
        await until(() => [...document.querySelectorAll('tbody td')]
          .some(td => td.textContent === '1042'))
    }"""
    )
    page.wait_for_timeout(350)
    stored_light = page.evaluate(
        """async () => {
        const workspace = JSON.parse(localStorage.getItem('bloodlite.workspace') || 'null')
        const rec = await new Promise(resolve => {
          const q = indexedDB.open('bloodlite-local')
          q.onsuccess = () => {
            const g = q.result.transaction('kv').objectStore('kv').get('snapshot')
            g.onsuccess = () => resolve(g.result || null)
            g.onerror = () => resolve(null)
          }
          q.onerror = () => resolve(null)
        })
        return {theme: localStorage.getItem('bloodlite.theme'),
          workspace: workspace ? {table: workspace.currentTable, tab: workspace.tab,
            filter: workspace.states?.orders} : null,
          snapshot: rec ? {demo: !!rec.demo, name: rec.name, size: rec.size} : null}
    }"""
    )
    t0 = time.monotonic()
    page.reload(wait_until="commit")
    page.wait_for_selector("#chrome .light", timeout=12000)
    page.wait_for_function(
        """() => document.querySelector('#title')?.textContent === 'orders' &&
          [...document.querySelectorAll('tbody td')].some(td => td.textContent === '1042') &&
          document.querySelector('#file')?.textContent.includes('synthetic.db')""",
        timeout=12000,
    )
    light_restore_wall = (time.monotonic() - t0) * 1000
    light_perf = perf_snapshot(page)
    light_state = page.evaluate(
        """() => ({
          theme: document.querySelector('#chrome').firstElementChild.className,
          storedTheme: localStorage.getItem('bloodlite.theme'),
          title: document.querySelector('#title').textContent,
          rowText: document.querySelector('tbody tr')?.textContent.trim(),
          sidebarExpanded: document.querySelector('#sidebarToggle').getAttribute('aria-expanded'),
          file: document.querySelector('#file').textContent.trim(),
        })"""
    )
    light_state["workers"] = len(page.workers)
    persist["light_synthetic"] = {
        "stored_before_reload": stored_light,
        "restore_wall_ms": round(light_restore_wall, 2),
        "restore_ready_perf_ms": round(light_perf["ready"], 2),
        "transfer": light_perf["transfer"],
        "state": light_state,
    }
    context.close()
    result["local"]["persistence"] = persist

    print("[local] offline after ready + zero requests", flush=True)
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    page = context.new_page()
    page.set_default_timeout(12000)
    errors_offline = []
    page.on("console", lambda m: errors_offline.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors_offline.append(str(e)))
    page.goto(url, wait_until="commit")
    page.wait_for_selector("#open:enabled")
    post_ready = []
    context.on(
        "request",
        lambda r: post_ready.append(r.url) if not r.url.startswith(("blob:", "data:")) else None,
    )
    context.set_offline(True)
    offline = page.evaluate(
        """async () => {
        const frame = () => new Promise(requestAnimationFrame)
        const until = async (test, limit=8000) => {
          const end = performance.now() + limit
          while (!test()) { if (performance.now() > end) throw Error('timeout'); await frame() }
          await frame(); await frame()
        }
        const t = performance.now()
        document.querySelector('#demo').click()
        await until(() => document.querySelectorAll('tbody tr').length > 0)
        const btn = [...document.querySelectorAll('#objects button')]
          .find(b => b.textContent.trim() === 'records')
        btn.click()
        await until(() => document.querySelector('#title').textContent === 'records' &&
          document.querySelectorAll('tbody tr').length > 0)
        document.querySelector('#filter').click()
        await until(() => document.querySelector('#filters').open)
        const f = document.querySelector('#field'); f.value='id'
        f.dispatchEvent(new Event('change', {bubbles:true}))
        const v = document.querySelector('#value'); v.value='500000'
        v.dispatchEvent(new Event('input', {bubbles:true}))
        document.querySelector('#apply').click()
        await until(() => document.querySelector('tbody tr:only-child td:nth-child(2)')?.textContent === '500000')
        document.querySelector('#sql').click()
        const q = document.querySelector('#query')
        q.value = 'SELECT COUNT(*) AS n FROM records'
        q.dispatchEvent(new Event('input', {bubbles:true}))
        document.querySelector('#run').click()
        await until(() => [...document.querySelectorAll('tbody td')]
          .some(td => td.textContent === '1000000'))
        return {ms: performance.now() - t, title: document.querySelector('#title').textContent}
    }"""
    )
    result["local"]["offline_after_ready"] = {
        "flow": offline,
        "post_ready_requests": post_ready,
        "console_errors": errors_offline,
    }
    context.close()

    print("[local] memory", flush=True)
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    page = context.new_page()
    page.goto(url, wait_until="commit")
    page.wait_for_selector("#open:enabled")
    mem = {"ready": {"page": page_memory(page), "process": process_memory(os.getpid())}}
    page.click("#demo")
    page.wait_for_selector("tbody tr")
    page.wait_for_timeout(200)
    mem["demo_open"] = {"page": page_memory(page), "process": process_memory(os.getpid())}
    page.click("#objects >> text=records")
    page.wait_for_function("document.querySelector('#title').textContent === 'records'")
    page.wait_for_selector("tbody tr")
    page.wait_for_timeout(200)
    mem["records"] = {"page": page_memory(page), "process": process_memory(os.getpid())}
    page.click("#file")
    page.click("text=Close database")
    if page.locator('#content button:text-is("Close database")').count():
        page.click('#content button:text-is("Close database")')
    page.wait_for_selector("#start", state="visible")
    page.wait_for_timeout(200)
    mem["after_close"] = {"page": page_memory(page), "process": process_memory(os.getpid())}
    result["local"]["memory"] = mem
    context.close()

    print("[local] 20 open/close/switch cycles", flush=True)
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    page = context.new_page()
    page.set_default_timeout(12000)
    cycle_errors = []
    dialogs = []
    page.on("console", lambda m: cycle_errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: cycle_errors.append(str(e)))
    page.on("dialog", lambda d: (dialogs.append(d.message), d.accept()))
    page.goto(url, wait_until="commit")
    page.wait_for_selector("#open:enabled")
    cycles = []
    t_cycles = time.monotonic()

    def wait_workers(n, limit=2000):
        end = time.monotonic() + limit / 1000
        while time.monotonic() < end:
            if len(page.workers) == n:
                return len(page.workers)
            page.wait_for_timeout(10)
        return len(page.workers)

    for i in range(20):
        c = {"i": i}
        page.click("#demo")
        page.wait_for_selector('#file:has-text("Bookshop.db")')
        page.wait_for_selector("tbody tr")
        c["workers_demo"] = len(page.workers)
        page.set_input_files(
            "#picker",
            dict(
                name="synthetic.db",
                mimeType="application/octet-stream",
                buffer=fixtures["sample"],
            ),
        )
        page.wait_for_selector('#file:has-text("synthetic.db")')
        page.wait_for_selector("tbody tr")
        c["workers_replace"] = len(page.workers)
        # switch back through the database menu
        page.click("#file")
        page.wait_for_selector(".db-switcher")
        row = page.locator('.db-switch-row:has-text("Bookshop.db")')
        c["switch_available"] = row.count() >= 1
        if c["switch_available"]:
            row.first.click()
            page.wait_for_selector('#file:has-text("Bookshop.db")')
            page.wait_for_selector("tbody tr")
        c["workers_switch"] = len(page.workers)
        page.click("#file")
        page.click('button:text-is("Close database")')
        if page.locator('#content button:text-is("Close database")').count():
            page.click('#content button:text-is("Close database")')
        page.wait_for_selector("#start", state="visible")
        c["workers_close"] = wait_workers(0)
        state = page.evaluate(
            """async () => {
            const keys = Object.keys(localStorage).sort()
            const session = sessionStorage.length
            const snap = await new Promise(resolve => {
              const q = indexedDB.open('bloodlite-local')
              q.onsuccess = () => {
                const g = q.result.transaction('kv').objectStore('kv').get('snapshot')
                g.onsuccess = () => resolve(g.result || null)
                g.onerror = () => resolve(null)
              }
              q.onerror = () => resolve(null)
            })
            return {local: keys, session, snapshot: !!snap,
              workspace: localStorage.getItem('bloodlite.workspace') !== null,
              theme: localStorage.getItem('bloodlite.theme')}
        }"""
        )
        c["storage"] = state
        c["storage_ok"] = (
            state["local"] == ["bloodlite.theme"]
            and state["session"] == 0
            and not state["snapshot"]
            and not state["workspace"]
        )
        cycles.append(c)
    result["local"]["cycles"] = {
        "n": len(cycles),
        "wall_ms": round((time.monotonic() - t_cycles) * 1000, 2),
        "all_ok": all(
            c["workers_demo"] == 1
            and c["workers_replace"] == 1
            and c["workers_switch"] == 1
            and c["workers_close"] == 0
            and c["storage_ok"]
            for c in cycles
        ),
        "max_workers": max(
            max(c["workers_demo"], c["workers_replace"], c["workers_switch"])
            for c in cycles
        ),
        "storage_all_clean": all(c["storage_ok"] for c in cycles),
        "switch_available_all": all(c["switch_available"] for c in cycles),
        "dialogs": len(dialogs),
        "console_errors": cycle_errors,
        "sample": cycles[:2],
    }
    context.close()

    if not args.skip_heavy:
        print("[local] wide grid diagonal scroll", flush=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()
        page.set_default_timeout(15000)
        page.goto(url, wait_until="commit")
        page.wait_for_selector("#open:enabled")
        page.set_input_files(
            "#picker",
            dict(
                name="wide100.db",
                mimeType="application/octet-stream",
                buffer=fixtures["wide"],
            ),
        )
        page.wait_for_selector('#title:has-text("wide")')
        page.wait_for_selector("tbody tr[data-index]")
        scroll = page.evaluate(
            """async () => {
            const grid = document.querySelector('#grid')
            const raf = () => new Promise(requestAnimationFrame)
            let last = await raf()
            const baseline = []
            for (let i = 0; i < 90; i++) {
              const ts = await raf(); baseline.push(ts - last); last = ts
            }
            const maxY = Math.max(0, grid.scrollHeight - grid.clientHeight)
            const maxX = Math.max(0, grid.scrollWidth - grid.clientWidth)
            const frames = []
            for (let tr = 0; tr < 20; tr++) {
              const forward = tr % 2 === 0
              for (let f = 1; f <= 36; f++) {
                const p = f / 36
                const q = forward ? p : 1 - p
                grid.scrollTop = maxY * q
                grid.scrollLeft = maxX * q
                const ts = await raf(); frames.push(ts - last); last = ts
              }
            }
            return {
              baseline, frames, maxX, maxY,
              rows: document.querySelectorAll('tbody tr').length,
              cols: document.querySelectorAll('thead th').length,
              tableWidth: document.querySelector('#grid table')?.style.width,
            }
        }"""
        )
        result["local"]["wide_scroll"] = {
            "maxX": scroll["maxX"],
            "maxY": scroll["maxY"],
            "mounted_rows": scroll["rows"],
            "header_cols": scroll["cols"],
            "table_width": scroll["tableWidth"],
            "baseline_ms": stats([v for v in scroll["baseline"] if v > 0]),
            "frame_ms": stats([v for v in scroll["frames"] if v > 0]),
        }
        context.close()


def run_prod_startup(browser, args, result):
    print("[prod] startup fresh/warm", flush=True)
    fresh = startup_series(browser, PROD, args.samples_prod, warm=False)
    warm = startup_series(browser, PROD, args.samples_prod, warm=True)
    result["prod"]["startup"] = {
        "fresh": summary_startup(fresh),
        "warm": summary_startup(warm),
    }
    # Check asset hashes/headers
    ip = result["prod"]["ip"]
    checks = {}
    with tempfile.TemporaryDirectory() as tmp:
        for idx, rel in enumerate(
            ["", "assets/" + result["prod"]["assets"]["css"], "assets/" + result["prod"]["assets"]["js"], "icon.svg"]
        ):
            url = PROD + rel if rel else PROD
            hpath = Path(tmp) / f"h{idx}.txt"
            bpath = Path(tmp) / f"b{idx}"
            try:
                p = subprocess.run(
                    [
                        "curl", "-sS", "--compressed", "--resolve", f"{HOST}:443:{ip}",
                        "-D", str(hpath), "-o", str(bpath), "--max-time", "30",
                        "-w", "%{http_code} %{size_download}", url,
                    ],
                    capture_output=True,
                    text=True,
                    timeout=35,
                )
                head = hpath.read_text("latin1") if hpath.exists() else ""
                body = bpath.read_bytes() if bpath.exists() else b""
                hdr = {}
                for line in head.splitlines()[1:]:
                    if ":" in line:
                        k, v = line.split(":", 1)
                        hdr[k.strip().lower()] = v.strip()
                parts = p.stdout.strip().split()
                checks[rel or "/"] = {
                    "status": int(parts[0]) if parts else None,
                    "wire_curl_bytes": int(parts[1]) if len(parts) > 1 else None,
                    "sha256": hashlib.sha256(body).hexdigest(),
                    "bytes": len(body),
                    "cache_control": hdr.get("cache-control"),
                    "content_encoding": hdr.get("content-encoding"),
                    "cf_cache_status": hdr.get("cf-cache-status"),
                }
            except Exception as e:
                checks[rel or "/"] = {"error": str(e)}
    result["prod"]["asset_checks"] = checks


def run_prod_functional(browser, args, fixtures, result):
    print("[prod] functional/open demo/SQL/offline", flush=True)
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    page = context.new_page()
    page.set_default_timeout(15000)
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(PROD, wait_until="commit")
    page.wait_for_selector("#open:enabled")
    func = {}
    func["demo_open"] = page.evaluate(
        """async () => {
        const frame = () => new Promise(requestAnimationFrame)
        const until = async (test, limit=10000) => {
          const end = performance.now() + limit
          while (!test()) { if (performance.now() > end) throw Error('timeout'); await frame() }
          await frame(); await frame()
        }
        const t = performance.now()
        document.querySelector('#demo').click()
        await until(() => document.querySelectorAll('tbody tr').length > 0)
        return {ms: performance.now() - t,
          rows: document.querySelectorAll('tbody tr').length,
          title: document.querySelector('#title').textContent}
    }"""
    )
    func["records_first_rows"] = page.evaluate(
        """async () => {
        const frame = () => new Promise(requestAnimationFrame)
        const until = async (test, limit=10000) => {
          const end = performance.now() + limit
          while (!test()) { if (performance.now() > end) throw Error('timeout'); await frame() }
          await frame(); await frame()
        }
        const t = performance.now()
        const btn = [...document.querySelectorAll('#objects button')]
          .find(b => b.textContent.trim() === 'records')
        btn.click()
        await until(() => document.querySelector('#title').textContent === 'records' &&
          document.querySelectorAll('tbody tr').length > 0)
        return {ms: performance.now() - t,
          rows: document.querySelectorAll('tbody tr').length,
          status: document.querySelector('#status').textContent}
    }"""
    )
    func["sql_count"] = page.evaluate(
        """async () => {
        const frame = () => new Promise(requestAnimationFrame)
        const until = async (test, limit=15000) => {
          const end = performance.now() + limit
          while (!test()) { if (performance.now() > end) throw Error('timeout'); await frame() }
          await frame(); await frame()
        }
        document.querySelector('#sql').click()
        const q = document.querySelector('#query')
        q.value = 'SELECT COUNT(*) AS n FROM records'
        q.dispatchEvent(new Event('input', {bubbles:true}))
        const t = performance.now()
        document.querySelector('#run').click()
        await until(() => [...document.querySelectorAll('tbody td')]
          .some(td => td.textContent === '1000000'))
        return {ms: performance.now() - t,
          row: document.querySelector('tbody tr')?.textContent.trim(),
          status: document.querySelector('#status').textContent}
    }"""
    )
    result["prod"]["functional"] = func
    result["prod"]["functional_console_errors"] = errors
    context.close()

    # Offline-after-ready production
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    page = context.new_page()
    page.set_default_timeout(15000)
    errors2 = []
    page.on("console", lambda m: errors2.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors2.append(str(e)))
    page.goto(PROD, wait_until="commit")
    page.wait_for_selector("#open:enabled")
    post_ready = []
    context.on(
        "request",
        lambda r: post_ready.append(r.url) if not r.url.startswith(("blob:", "data:")) else None,
    )
    context.set_offline(True)
    offline = page.evaluate(
        """async () => {
        const frame = () => new Promise(requestAnimationFrame)
        const until = async (test, limit=10000) => {
          const end = performance.now() + limit
          while (!test()) { if (performance.now() > end) throw Error('timeout'); await frame() }
          await frame(); await frame()
        }
        document.querySelector('#demo').click()
        await until(() => document.querySelectorAll('tbody tr').length > 0)
        document.querySelector('#sql').click()
        const q = document.querySelector('#query')
        q.value = 'SELECT COUNT(*) AS n FROM records'
        q.dispatchEvent(new Event('input', {bubbles:true}))
        document.querySelector('#run').click()
        await until(() => [...document.querySelectorAll('tbody td')]
          .some(td => td.textContent === '1000000'))
        return {row: document.querySelector('tbody tr')?.textContent.trim()}
    }"""
    )
    result["prod"]["offline_after_ready"] = {
        "flow": offline,
        "post_ready_requests": post_ready,
        "console_errors": errors2,
    }
    context.close()


def http_load(ip, assets, result, sizes, total=120, concurrency=10):
    print("[prod] HTTP load", flush=True)
    urls = [
        PROD,
        PROD + "assets/" + assets["css"],
        PROD + "assets/" + assets["js"],
        PROD + "icon.svg",
    ]
    expected = {
        PROD: sizes["index"],
        PROD + "assets/" + assets["css"]: sizes["css"],
        PROD + "assets/" + assets["js"]: sizes["js"],
        PROD + "icon.svg": sizes["icon"],
    }
    jobs = [urls[i % len(urls)] for i in range(total)]
    random.Random(20270101).shuffle(jobs)

    def one(url):
        cmd = [
            "curl", "-sS", "--resolve", f"{HOST}:443:{ip}",
            "--max-time", "25", "-o", "/dev/null",
            "-w", "%{http_code} %{time_starttransfer} %{time_total} %{size_download}",
            url,
        ]
        start = time.monotonic()
        p = subprocess.run(cmd, capture_output=True, text=True)
        wall = (time.monotonic() - start) * 1000
        if p.returncode != 0 or not p.stdout.strip():
            return {"url": url, "error": p.stderr.strip() or f"curl {p.returncode}", "wall": wall}
        try:
            code, ttfb, total_t, size = p.stdout.split()[:4]
            row = {
                "url": url,
                "status": int(code),
                "ttfb_ms": float(ttfb) * 1000,
                "total_ms": float(total_t) * 1000,
                "wall_ms": wall,
                "bytes": int(size),
            }
            if row["status"] == 200 and row["bytes"] != expected[url]:
                row["error"] = f"unexpected body size {row['bytes']} != {expected[url]}"
            elif row["status"] != 200:
                row["error"] = f"HTTP {row['status']}"
            return row
        except Exception as e:
            return {"url": url, "error": str(e) + " " + p.stdout, "wall": wall}

    with ThreadPoolExecutor(max_workers=concurrency) as ex:
        rows = list(ex.map(one, jobs))
    by_url = {}
    for u in urls:
        subset = [r for r in rows if r["url"] == u]
        ok = [r for r in subset if "error" not in r and r.get("status") == 200]
        by_url[u] = {
            "n": len(subset),
            "ok": len(ok),
            "errors": [r for r in subset if r not in ok],
            "total_ms": stats([r["total_ms"] for r in ok]),
            "ttfb_ms": stats([r["ttfb_ms"] for r in ok]),
            "bytes": stats([r["bytes"] for r in ok]),
        }
    ok_all = [r for r in rows if "error" not in r and r.get("status") == 200]
    result["prod"]["http_load"] = {
        "total_requests": total,
        "concurrency": concurrency,
        "ok": len(ok_all),
        "errors": len(rows) - len(ok_all),
        "total_ms": stats([r["total_ms"] for r in ok_all]),
        "ttfb_ms": stats([r["ttfb_ms"] for r in ok_all]),
        "by_url": by_url,
        "error_samples": [r for r in rows if r not in ok_all][:5],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="benchmarks/launch-probe.json")
    parser.add_argument("--samples-local", type=int, default=20)
    parser.add_argument("--samples-prod", type=int, default=10)
    parser.add_argument("--targets", default="local,prod")
    parser.add_argument("--skip-heavy", action="store_true")
    parser.add_argument("--skip-http-load", action="store_true")
    args = parser.parse_args()

    targets = set(args.targets.split(","))
    try:
        from fixture import sample
    except Exception:
        sample = lambda: b""

    try:
        from serve import Handler, ThreadingHTTPServer
    except Exception:
        Handler = ThreadingHTTPServer = None

    class Quiet(Handler):
        def log_message(self, *a):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Quiet)
    Thread(target=server.serve_forever, daemon=True).start()
    fixtures = {
        "url": f"http://127.0.0.1:{server.server_port}/",
        "sample": sample(),
        "wide": make_wide_db(),
    }

    dist = digest_dir("dist")
    assets = {
        "css": next(Path(f["path"]).name for f in dist["files"] if f["path"].endswith(".css")),
        "js": next(Path(f["path"]).name for f in dist["files"] if f["path"].endswith(".js")),
    }
    result = {
        "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "environment": {
            "host": platform.platform(),
            "machine": platform.machine(),
            "python": platform.python_version(),
            "node": subprocess.check_output(["node", "--version"], text=True).strip(),
            "sqlite": sqlite3.sqlite_version,
            "chromium": CHROME,
            "chromium_version": None,
            "cwd": os.getcwd(),
        },
        "source": {
            "git_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
            "git_status_porcelain": subprocess.check_output(
                ["git", "status", "--porcelain"], text=True
            ).strip().splitlines(),
            "dist": dist,
            "fixtures": {
                "wide_raw": len(fixtures["wide"]),
                "synthetic_sha256": hashlib.sha256(fixtures["sample"]).hexdigest(),
            },
        },
        "local": {},
        "prod": {"ip": resolve_prod(), "assets": assets},
    }
    if not os.environ.get("CHROMIUM") and not Path(CHROME).exists():
        raise SystemExit(f"Chromium missing: {CHROME}; set CHROMIUM")

    ip = result["prod"]["ip"]
    with __import__("playwright.sync_api", fromlist=["sync_playwright"]).sync_playwright() as pw:
        if "local" in targets:
            browser = launch_browser(pw)
            result["environment"]["chromium_version"] = browser.version
            try:
                run_local(browser, args, fixtures, result)
            finally:
                browser.close()
        if "prod" in targets and ip:
            browser = launch_browser(pw, ip=ip)
            if not result["environment"]["chromium_version"]:
                result["environment"]["chromium_version"] = browser.version
            try:
                run_prod_startup(browser, args, result)
                run_prod_functional(browser, args, fixtures, result)
            finally:
                browser.close()
            if not args.skip_http_load:
                sizes = {
                    "index": next(f["raw"] for f in dist["files"] if f["path"] == "dist/index.html"),
                    "css": next(f["raw"] for f in dist["files"] if f["path"] == "dist/assets/" + assets["css"]),
                    "js": next(f["raw"] for f in dist["files"] if f["path"] == "dist/assets/" + assets["js"]),
                    "icon": next(f["raw"] for f in dist["files"] if f["path"] == "dist/icon.svg"),
                }
                http_load(ip, assets, result, sizes)
        elif "prod" in targets:
            result["prod"]["error"] = "DNS resolution failed"
    server.shutdown()
    result["ended"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    out = Path(args.out)
    out.write_text(json.dumps(result, indent=2) + "\n")
    print("wrote", out)


if __name__ == "__main__":
    main()
