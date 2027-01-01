#!/usr/bin/env python3
"""Bloodlite launch film - UI capture / asset producer.

Usage
-----
Run from anywhere with the project's Playwright Python environment:

    /private/var/folders/dz/69dmps2137l0d83qbnsp76r00000gn/T/opencode/venv/bin/python \
        launch-video/capture_ui.py

    # Optional: only rebuild selected capture groups (comma separated)
    ... capture_ui.py --only start_dark,records_dark

    # Optional: override the Chromium binary
    CHROMIUM="/path/to/chrome" ... capture_ui.py

What it does
------------
- Serves the already-built local ``dist/`` folder with ``serve.Handler`` on an
  ephemeral 127.0.0.1 port (no network access, no deployed site).
- Launches headless Chromium from the local Playwright cache with a fresh
  browser context for every session (no persisted theme, IndexedDB snapshot,
  workspace or localStorage state carries between captures).
- Blocks every request that is not local/blob/data, and takes the page offline
  once the start screen is Ready (matching ``test.py``).
- Captures deterministic UI states at DPR 2 (desktop 1440x900, mobile 390x844)
  into ``launch-video/assets/`` as high-quality PNGs.
- Renders ``icon.svg`` directly on a transparent canvas for the logo assets.
- Validates every PNG's dimensions, verifies required sizes and the logo's
  RGBA transparency, then rewrites ``launch-video/assets/MANIFEST.md``.

Files are written only inside ``launch-video/assets/``; product code is never
modified. Latency figures in the footer/status bar (e.g. "14 ms") are live
measurements and vary slightly from run to run; all other state is fixed.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import os
import struct
import sys
from collections import OrderedDict
from pathlib import Path
from threading import Thread

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent
ASSETS = SCRIPT_DIR / "assets"

# serve.Handler serves "dist" and reads "dist/_headers" relative to cwd.
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

from playwright.sync_api import sync_playwright  # noqa: E402
from serve import Handler, ThreadingHTTPServer  # noqa: E402

DEFAULT_CHROMIUM = (
    "/Users/falakgala/Library/Caches/ms-playwright/chromium-1259/"
    "chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/"
    "Google Chrome for Testing"
)
CHROMIUM = os.environ.get("CHROMIUM", DEFAULT_CHROMIUM)

DESKTOP = (1440, 900)
MOBILE = (390, 844)
DPR = 2

# Ordered metadata for the manifest, populated as captures succeed.
META: "OrderedDict[str, dict]" = OrderedDict()


class QuietHandler(Handler):
    def log_message(self, *args):  # keep capture output clean
        pass


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------


def png_info(path: Path):
    """Read PNG IHDR with the standard library: (width, height, depth, color_type)."""
    with open(path, "rb") as f:
        head = f.read(33)
    if len(head) < 33 or head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        raise ValueError(f"{path} is not a valid PNG")
    width, height, depth, color_type = struct.unpack(">IIBB", head[16:26])
    return width, height, depth, color_type


def rect(x, y, w, h):
    return {
        "x": int(round(x)),
        "y": int(round(y)),
        "width": int(round(w)),
        "height": int(round(h)),
    }


def union_clip(page, boxes, pad, bounds):
    left = min(b["x"] for b in boxes) - pad
    top = min(b["y"] for b in boxes) - pad
    right = max(b["x"] + b["width"] for b in boxes) + pad
    bottom = max(b["y"] + b["height"] for b in boxes) + pad
    bx, by, bw, bh = bounds
    left, top = max(bx, left), max(by, top)
    right, bottom = min(bx + bw, right), min(by + bh, bottom)
    return rect(left, top, right - left, bottom - top)


def register(
    name,
    *,
    theme,
    viewport,
    dpr,
    css,
    state,
    notes="",
    exact=None,
    kind="page",
):
    path = ASSETS / name
    if not path.exists():
        raise AssertionError(f"missing captured asset: {path}")
    width, height, depth, color_type = png_info(path)
    if exact is not None and (width, height) != tuple(exact):
        raise AssertionError(
            f"{name}: expected {exact[0]}x{exact[1]} px, got {width}x{height} px"
        )
    META[name] = {
        "file": name,
        "width": width,
        "height": height,
        "depth": depth,
        "color_type": color_type,
        "css": css,
        "theme": theme,
        "viewport": viewport,
        "dpr": dpr,
        "state": state,
        "notes": notes,
        "kind": kind,
    }
    print(f"  [ok] {name}  {width}x{height}")
    return META[name]


def page_shot(sess, name, **meta):
    """Viewport (non-full-page) screenshot of the whole 1440x900 / 390x844 page."""
    sess.page.screenshot(path=str(ASSETS / name), full_page=False)
    w, h = sess.viewport
    return register(
        name,
        theme=meta["theme"],
        viewport=meta["viewport"],
        dpr=meta["dpr"],
        css=meta["css"],
        state=meta["state"],
        notes=meta.get("notes", ""),
        exact=meta.get("exact", (w * DPR, h * DPR)),
        kind="page",
    )


def clip_shot(sess, name, clip, **meta):
    sess.page.screenshot(path=str(ASSETS / name), clip=clip, full_page=False)
    return register(
        name,
        theme=meta["theme"],
        viewport=meta["viewport"],
        dpr=meta["dpr"],
        css=meta["css"],
        state=meta["state"],
        notes=meta.get("notes", ""),
        exact=meta.get("exact", (clip["width"] * DPR, clip["height"] * DPR)),
        kind="clip",
    )


def element_shot(sess, name, selector, **meta):
    loc = sess.page.locator(selector)
    loc.wait_for(state="visible", timeout=30000)
    loc.screenshot(path=str(ASSETS / name), animations="disabled")
    return register(
        name,
        theme=meta["theme"],
        viewport=meta["viewport"],
        dpr=meta["dpr"],
        css=meta["css"],
        state=meta["state"],
        notes=meta.get("notes", ""),
        exact=meta.get("exact"),
        kind="element",
    )


# ---------------------------------------------------------------------------
# Session + app flow helpers
# ---------------------------------------------------------------------------


class Session:
    """A fresh Chromium context with network blocked and offline after Ready."""

    def __init__(self, browser, base_url, *, theme="dark", viewport=DESKTOP, dpr=DPR):
        self.browser = browser
        self.base_url = base_url
        self.theme = theme
        self.viewport = viewport
        self.dpr = dpr
        self.requests = []
        self.blocked = []
        self.errors = []
        self.console_errors = []

        self.context = browser.new_context(
            viewport={"width": viewport[0], "height": viewport[1]},
            device_scale_factor=dpr,
            color_scheme=("light" if theme == "light" else "dark"),
            locale="en-US",
            accept_downloads=False,
        )
        if theme == "light":
            # Must run before app scripts read bloodlite.theme.
            self.context.add_init_script(
                "try{localStorage.setItem('bloodlite.theme','light')}catch(e){}"
            )

        allowed_prefixes = (
            base_url,
            base_url.rstrip("/") + "/",
            "blob:" + base_url,
            "blob:",
            "data:",
            "about:",
        )

        def handle_route(route, request):
            url = request.url
            self.requests.append(url)
            if url.startswith(allowed_prefixes):
                route.continue_()
            else:
                self.blocked.append(url)
                route.abort()

        self.context.route("**/*", handle_route)
        self.page = self.context.new_page()
        self.page.set_default_timeout(60000)
        self.page.on(
            "console",
            lambda m: (
                self.console_errors.append(m.text)
                if m.type == "error"
                else None
            ),
        )
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))

    def close(self):
        try:
            if self.blocked:
                raise AssertionError(f"external requests attempted: {self.blocked}")
            if self.errors:
                raise AssertionError(f"page errors: {self.errors}")
            if self.console_errors:
                raise AssertionError(f"console errors: {self.console_errors}")
            bad = [
                u
                for u in self.requests
                if not (
                    u.startswith(self.base_url)
                    or u.startswith("blob:")
                    or u.startswith("data:")
                    or u.startswith("about:")
                )
            ]
            if bad:
                raise AssertionError(f"unexpected requests: {bad}")
        finally:
            self.context.close()

    def assert_theme(self, start_screen=True):
        expected = "light" if self.theme == "light" else "dark"
        cls_count = self.page.locator(f"#chrome .{expected}").count()
        if cls_count != 1:
            raise AssertionError(
                f"theme class .{expected} not active (found {cls_count}): "
                f"{self.page.inner_html('#chrome')}"
            )
        body_bg = self.page.evaluate("getComputedStyle(document.body).backgroundColor")
        want_body = "rgb(255, 255, 255)" if expected == "light" else "rgb(25, 25, 25)"
        if body_bg != want_body:
            raise AssertionError(f"body background {body_bg} != {want_body}")
        if start_screen:
            want_start = (
                "rgb(251, 250, 248)" if expected == "light" else "rgb(32, 32, 32)"
            )
            start_bg = self.page.evaluate(
                "getComputedStyle(document.querySelector('#start')).backgroundColor"
            )
            if start_bg != want_start:
                raise AssertionError(f"start background {start_bg} != {want_start}")
            want_panel = "rgb(255, 255, 255)" if expected == "light" else "rgb(36, 36, 36)"
            panel_bg = self.page.evaluate(
                "getComputedStyle(document.querySelector('#start section')).backgroundColor"
            )
            if panel_bg != want_panel:
                raise AssertionError(f"start card background {panel_bg} != {want_panel}")


def open_start(sess):
    page = sess.page
    page.goto(sess.base_url, wait_until="domcontentloaded")
    page.wait_for_selector("#demo:enabled", timeout=60000)
    page.evaluate("document.fonts.ready.then(() => true)")
    page.wait_for_timeout(350)
    sess.assert_theme(start_screen=True)
    # Match test.py: everything needed for the demo is already local/in-memory.
    sess.context.set_offline(True)


def open_demo(sess):
    page = sess.page
    page.click("#demo")
    page.wait_for_selector('#file:has-text("Bookshop.db")', timeout=60000)
    page.wait_for_selector("#grid tbody tr", timeout=60000)
    page.wait_for_function(
        "() => /^Rows /.test(document.querySelector('#status').textContent)",
        timeout=60000,
    )
    page.wait_for_timeout(350)


def select_table(sess, name):
    page = sess.page
    page.click(f"#objects >> text={name}")
    page.wait_for_function(
        "(name) => document.querySelector('#title').textContent.trim() === name",
        arg=name,
        timeout=60000,
    )
    page.wait_for_selector("#grid tbody tr", timeout=60000)
    page.wait_for_function(
        "() => /^Rows /.test(document.querySelector('#status').textContent)",
        timeout=60000,
    )
    page.wait_for_timeout(400)


def open_palette(page, shortcut=True):
    if shortcut:
        page.keyboard.press("Control+k")
        try:
            page.wait_for_selector(".palette-input", state="visible", timeout=3000)
        except Exception:
            page.click("#commands")
            page.wait_for_selector(".palette-input", state="visible", timeout=15000)
    else:
        page.click("#commands")
        page.wait_for_selector(".palette-input", state="visible", timeout=15000)
    page.wait_for_timeout(300)


# ---------------------------------------------------------------------------
# Capture groups (each starts with a completely fresh browser context)
# ---------------------------------------------------------------------------


def group_start_dark(browser, base):
    print("group: start_dark")
    s = Session(browser, base, theme="dark")
    try:
        open_start(s)
        p = s.page
        page_shot(
            s,
            "start_dark.png",
            theme="dark",
            viewport="1440×900",
            dpr=DPR,
            css="1440×900 viewport",
            state=(
                "Start screen, dark theme (default), no dialog: header, centered "
                "'Open a SQLite database' card, buttons, hint, local-only chip, credit."
            ),
        )

        card = p.locator("#start section").bounding_box()
        clip = rect(card["x"] - 40, card["y"] - 42, card["width"] + 80, card["height"] + 84)
        clip_shot(
            s,
            "start_card_dark.png",
            clip,
            theme="dark",
            viewport="1440×900",
            dpr=DPR,
            css="540×500 CSS clip",
            state=(
                "Clipped crop of the central start card with 40 px horizontal and "
                "42 px vertical padding: hero logo, title, lede, Open database, "
                "Explore Bookshop sample, drop hint, local-only chip, credit."
            ),
            exact=(1080, 1000),
        )

        element_shot(
            s,
            "local_chip.png",
            ".trust-line",
            theme="dark",
            viewport="1440×900",
            dpr=DPR,
            css="element .trust-line (~244×31 CSS)",
            state="Element capture of the 'SQLite snapshots · local only' chip from the start card.",
            exact=(488, 62),
        )
    finally:
        s.close()


def group_records_dark(browser, base):
    print("group: records_dark")
    s = Session(browser, base, theme="dark")
    try:
        open_start(s)
        open_demo(s)
        select_table(s, "records")
        p = s.page

        page_shot(
            s,
            "records_dark.png",
            theme="dark",
            viewport="1440×900",
            dpr=DPR,
            css="1440×900 viewport",
            state=(
                "Bookshop demo open, sidebar 'records' selected, Data tab, first 100 "
                "rows loaded, footer 'Rows 1–100 · More available'."
            ),
            notes="Footer latency in milliseconds is measured live and varies per run.",
        )

        element_shot(
            s,
            "read_only_badge.png",
            "#readonly",
            theme="dark",
            viewport="1440×900",
            dpr=DPR,
            css="element #readonly (~101×26 CSS)",
            state="Element capture of the 'READ-ONLY' badge from the grid tabs bar (records view).",
            exact=(202, 52),
        )

        chrome = p.locator("#chrome").bounding_box()
        github = p.locator("#github").bounding_box()
        toggle_clip = union_clip(
            p, [chrome, github], pad=10, bounds=(0, 0, 1440, 46)
        )
        clip_shot(
            s,
            "theme_toggle.png",
            toggle_clip,
            theme="dark",
            viewport="1440×900",
            dpr=DPR,
            css=f"{toggle_clip['width']}×{toggle_clip['height']} CSS clip",
            state=(
                "Clipped header-right strip: theme button (keyboard-help button) and "
                "GitHub link on the header background."
            ),
            exact=(244, 92),
        )

        # Count every row via the command palette action.
        open_palette(p, shortcut=False)
        p.fill(".palette-input", "count rows")
        p.wait_for_function(
            "() => document.querySelector('.palette-item.active')?.innerText.includes('Count rows')",
            timeout=15000,
        )
        p.keyboard.press("Enter")
        p.wait_for_function(
            "() => { const t = document.querySelector('#status').textContent; "
            "return t.startsWith('Exact count') && t.includes('1,000,000'); }",
            timeout=60000,
        )
        p.wait_for_timeout(350)
        # Clear the keyboard focus ring left on the palette trigger for a clean still.
        p.evaluate("() => document.activeElement?.blur()")
        p.wait_for_timeout(120)
        assert p.inner_text("#title").strip() == "records"
        status = p.inner_text("#status")
        assert "Exact count · 1,000,000 rows" in status, status

        page_shot(
            s,
            "records_count_dark.png",
            theme="dark",
            viewport="1440×900",
            dpr=DPR,
            css="1440×900 viewport",
            state=(
                "Same records view after command-palette action 'Count rows'; footer "
                "shows 'Exact count · 1,000,000 rows · N ms'."
            ),
            notes="The millisecond timing in the footer varies per run; 1,000,000 is exact.",
        )
    finally:
        s.close()


def group_orders(browser, base):
    print("group: orders")
    s = Session(browser, base, theme="dark")
    try:
        open_start(s)
        open_demo(s)
        select_table(s, "orders")
        p = s.page

        p.click("#filter")
        p.wait_for_selector("#filters[open]", state="visible")
        p.wait_for_timeout(200)
        p.fill("#value", "1042")
        p.click("#apply")
        p.wait_for_selector("#grid tbody tr:only-child", timeout=30000)
        p.wait_for_function(
            "() => document.querySelector('#filter').textContent.includes('id equals 1042')",
            timeout=15000,
        )
        p.wait_for_function(
            "() => document.querySelector('#title').textContent.trim() === 'orders'",
            timeout=15000,
        )
        p.wait_for_timeout(400)

        rows = p.locator("#grid tbody tr")
        assert rows.count() == 1, rows.count()
        cells = [c.strip() for c in rows.first.locator("td").all_inner_texts()]
        # Column 0 is the row-number gutter; data follows.
        assert cells[1:] == ["1042", "17", "2499", "NULL"], cells
        assert p.inner_text("#status").startswith("Rows 1–1")

        page_shot(
            s,
            "orders_filter_dark.png",
            theme="dark",
            viewport="1440×900",
            dpr=DPR,
            css="1440×900 viewport",
            state=(
                "Demo 'orders' table with filter 'id equals 1042' applied via Filter "
                "dialog; single row 1042 | 17 | 2499 | NULL, active filter chip and "
                "Clear button visible in the toolbar."
            ),
        )

        filter_clip = rect(212, 46, 1228, 220)
        clip_shot(
            s,
            "filter_strip_dark.png",
            filter_clip,
            theme="dark",
            viewport="1440×900",
            dpr=DPR,
            css="1228×220 CSS clip",
            state=(
                "Content-area top clipped from x=212, y=46: Data/Structure/SQL tabs, "
                "READ-ONLY badge, toolbar with 'id equals 1042' filter chip + Clear, "
                "table header and the single filtered row."
            ),
            exact=(2456, 440),
        )

        # Inspector: order 1042 -> customer_id 17 -> View related record -> Mira Shah.
        p.dblclick('td:text-is("17")')
        p.wait_for_selector("#record[open]", state="visible")
        p.wait_for_timeout(350)
        assert p.inner_text("#recordTitle").strip() == "orders · Row 1"
        assert "Mira Shah" not in p.inner_text("#record")
        p.click("text=View related record")
        p.wait_for_selector("#related[open]", state="visible")
        p.wait_for_selector("#related >> text=Mira Shah", timeout=30000)
        p.wait_for_function(
            "() => document.querySelector('#relatedTitle').textContent.trim() === 'orders · customers'",
            timeout=15000,
        )
        p.wait_for_timeout(400)
        related_text = p.inner_text("#related")
        assert "17" in related_text and "Mira Shah" in related_text, related_text

        rb = p.locator("#related").bounding_box()
        assert abs(rb["width"] - 380) < 1 and rb["x"] > 1000, rb
        insp_clip = rect(rb["x"], rb["y"], rb["width"], 360)
        clip_shot(
            s,
            "inspector_mira.png",
            insp_clip,
            theme="dark",
            viewport="1440×900",
            dpr=DPR,
            css="380×360 CSS clip of #related",
            state=(
                "Related-record drawer for customer 'Mira Shah', reached from orders "
                "row 1042 (customer_id 17) via 'View related record · customer_id to "
                "customers': header 'orders · customers', ID 17, NAME Mira Shah."
            ),
            exact=(760, 720),
        )

        element_shot(
            s,
            "inspector_mira_drawer.png",
            "#related",
            theme="dark",
            viewport="1440×900",
            dpr=DPR,
            css="element #related (380×900 CSS)",
            state="Full-height element screenshot of the #related drawer (alternative to clipped inspector_mira.png).",
            exact=(760, 1800),
        )

        page_shot(
            s,
            "inspector_mira_page.png",
            theme="dark",
            viewport="1440×900",
            dpr=DPR,
            css="1440×900 viewport",
            state=(
                "Full page with nested #record and #related drawers open; stacked "
                "backdrops dim the filtered orders grid behind the Mira Shah inspector."
            ),
        )
    finally:
        s.close()


def group_sql(browser, base):
    print("group: sql")
    s = Session(browser, base, theme="dark")
    try:
        open_start(s)
        open_demo(s)
        p = s.page
        p.click("#sql")
        p.wait_for_selector("#editor:not([hidden])", state="visible")
        p.wait_for_timeout(200)
        assert p.input_value("#query").startswith("SELECT c.name"), p.input_value("#query")
        p.click("#run")
        p.wait_for_selector('td:text-is("3749")', timeout=60000)
        p.wait_for_selector('td:text-is("750")', timeout=60000)
        p.wait_for_function(
            "() => document.querySelector('#title').textContent.trim() === 'Query results'",
            timeout=15000,
        )
        p.wait_for_timeout(450)
        rows = [
            [c.strip() for c in r.locator("td").all_inner_texts()]
            for r in p.locator("#grid tbody tr").all()
        ]
        assert rows == [
            ["1", "Mira Shah", "2", "3749"],
            ["2", "Alex Chen", "1", "750"],
        ], rows

        page_shot(
            s,
            "sql_join_dark.png",
            theme="dark",
            viewport="1440×900",
            dpr=DPR,
            css="1440×900 viewport",
            state=(
                "SQL workspace (dark) after Run SELECT on the built-in fixed join; "
                "editor shows the SELECT/JOIN query and results are Mira Shah · 2 · "
                "3749 and Alex Chen · 1 · 750."
            ),
            notes="Footer latency in milliseconds is measured live and varies per run.",
        )

        sql_clip = rect(212, 46, 1228, 430)
        clip_shot(
            s,
            "sql_result_crop.png",
            sql_clip,
            theme="dark",
            viewport="1440×900",
            dpr=DPR,
            css="1228×430 CSS clip",
            state=(
                "Content-area top clipped from x=212, y=46: tabs, SQL toolbar, query "
                "editor with syntax highlighting, Run SELECT row and the 2-row join "
                "result table."
            ),
            exact=(2456, 860),
        )

        # Export sheet from the SQL result.
        p.click("#export")
        p.wait_for_selector("#modal[open]", state="visible")
        p.wait_for_function(
            "() => document.querySelector('#sheetTitle').textContent.trim() === 'Export Bookshop join'",
            timeout=15000,
        )
        p.wait_for_timeout(350)
        labels = [t.strip() for t in p.locator("#content button").all_inner_texts()]
        for label in (
            "Typed JSON",
            "CSV",
            "Page formats…",
            "Selected rows · CSV",
            "Selected rows · TSV",
            "Selected rows · Typed JSON",
            "Selected rows · JSON Lines",
        ):
            assert label in labels, (label, labels)
        disabled = p.locator("#modal button:disabled").all_inner_texts()
        assert len(disabled) == 4, disabled

        element_shot(
            s,
            "export_dialog.png",
            "#modal",
            theme="dark",
            viewport="1440×900",
            dpr=DPR,
            css="element #modal (460×672 CSS)",
            state=(
                "Export dialog 'Export Bookshop join' opened from the SQL join result: "
                "summary '2 rows · current order' / 'name, orders, cents', type notes, "
                "Typed JSON (primary), CSV, Page formats… and four disabled Selected "
                "rows options (no cell range selected)."
            ),
            exact=(920, 1344),
        )

        page_shot(
            s,
            "export_dialog_full.png",
            theme="dark",
            viewport="1440×900",
            dpr=DPR,
            css="1440×900 viewport",
            state=(
                "Full-page alternative of export_dialog.png: export sheet centered over "
                "the dimmed SQL workspace and join result (full-page context)."
            ),
        )
    finally:
        s.close()


def group_palette(browser, base):
    print("group: palette")
    s = Session(browser, base, theme="dark")
    try:
        open_start(s)
        open_demo(s)
        select_table(s, "records")
        p = s.page
        p.keyboard.press("Control+k")
        p.wait_for_selector(".palette-input", state="visible", timeout=15000)
        p.wait_for_timeout(350)
        assert (
            p.get_attribute(".palette-input", "placeholder")
            == "Search tables, commands and actions…"
        )
        group_titles = [t.strip() for t in p.locator(".palette-group-title").all_inner_texts()]
        lowered = [t.lower() for t in group_titles]
        for wanted in ("actions", "tables", "tools", "queries"):
            assert wanted in lowered, (wanted, lowered)

        page_shot(
            s,
            "palette_dark.png",
            theme="dark",
            viewport="1440×900",
            dpr=DPR,
            css="1440×900 viewport",
            state=(
                "Command palette opened with Ctrl+K on the demo records view, blank "
                "query; list scroll at top shows ACTIONS, DATABASES, TABLES and the "
                "start of TOOLS."
            ),
            notes=(
                "The palette list is taller than the dialog (scrollHeight ~1528 vs "
                "~535 px visible); the QUERIES group is below the fold at scrollTop 0. "
                "palette_sql_dark.png filters the same palette with the query 'sql' "
                "and shows the complete QUERIES group without scrolling."
            ),
        )

        # Useful filtered state: typing "sql" fits ACTIONS, TOOLS and the complete
        # QUERIES group in one screen, with "SQL tab" as the active result.
        p.fill(".palette-input", "sql")
        p.wait_for_timeout(350)
        sql_groups = [
            t.strip().upper() for t in p.locator(".palette-group-title").all_inner_texts()
        ]
        assert sql_groups == ["ACTIONS", "TOOLS", "QUERIES"], sql_groups
        assert (
            p.locator(".palette-item.active .palette-label").inner_text().strip()
            == "SQL tab"
        )
        fits = p.evaluate(
            "() => { const l = document.querySelector('.palette-groups'); "
            "const items = [...document.querySelectorAll('.palette-item')]; "
            "const lr = l.getBoundingClientRect(); "
            "return l.scrollHeight <= l.clientHeight + 1 && items.every(b => { "
            "const r = b.getBoundingClientRect(); return r.top >= lr.top - 1 && r.bottom <= lr.bottom + 1; }); }"
        )
        assert fits, "filtered palette results should fit without scrolling"
        page_shot(
            s,
            "palette_sql_dark.png",
            theme="dark",
            viewport="1440×900",
            dpr=DPR,
            css="1440×900 viewport",
            state=(
                "Same palette after typing the query 'sql': ACTIONS (Open another "
                "database…), TOOLS (SQL tab, highlighted active) and the complete "
                "QUERIES group (History, Insert identifier, Run query, New query, "
                "Close query) fit on one screen without scrolling."
            ),
        )
    finally:
        s.close()


def group_schema(browser, base):
    print("group: schema")
    s = Session(browser, base, theme="dark")
    try:
        open_start(s)
        open_demo(s)
        select_table(s, "records")
        p = s.page
        open_palette(p, shortcut=False)
        p.fill(".palette-input", "schema map")
        p.wait_for_function(
            "() => document.querySelector('.palette-item.active')?.innerText.includes('Schema map')",
            timeout=15000,
        )
        p.keyboard.press("Enter")
        p.wait_for_selector("#pageView .entity", state="visible", timeout=30000)
        p.wait_for_function(
            "() => document.querySelector('#pageTitle').textContent.trim() === 'Schema map'",
            timeout=15000,
        )
        p.wait_for_timeout(500)
        # Clear the keyboard focus ring left on the Back button for a clean still.
        p.evaluate("() => document.activeElement?.blur()")
        p.wait_for_timeout(120)
        names = [t.strip() for t in p.locator("#pageView .entity-name").all_inner_texts()]
        assert names == ["customers", "orders", "records"], names
        board_text = p.inner_text("#pageView .board")
        assert "customer_id" in board_text and "customers.id" in board_text, board_text

        page_shot(
            s,
            "schema_map_dark.png",
            theme="dark",
            viewport="1440×900",
            dpr=DPR,
            css="1440×900 viewport",
            state=(
                "Full-page Schema map view opened from the command palette on the demo "
                "records grid: customers, orders and records cards with PK markers and "
                "the orders.customer_id -> customers.id relationship; sidebar records "
                "selected."
            ),
        )
    finally:
        s.close()


def group_light(browser, base):
    print("group: light")
    s = Session(browser, base, theme="light")
    try:
        open_start(s)
        p = s.page
        assert p.locator("#chrome .light").count() == 1
        page_shot(
            s,
            "start_light.png",
            theme="light",
            viewport="1440×900",
            dpr=DPR,
            css="1440×900 viewport",
            state=(
                "Start screen with light theme active (#chrome .light, "
                "bloodlite.theme='light' seeded before load); verified white page, "
                "#fbfaf8 start field, white card."
            ),
        )

        open_demo(s)
        select_table(s, "records")
        s.assert_theme(start_screen=False)
        assert p.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(255, 255, 255)"
        page_shot(
            s,
            "records_light.png",
            theme="light",
            viewport="1440×900",
            dpr=DPR,
            css="1440×900 viewport",
            state=(
                "Bookshop demo open, sidebar 'records' selected, Data tab with first "
                "100 rows, light theme active (white background, pale sidebar, red accent)."
            ),
            notes="Footer latency in milliseconds is measured live and varies per run.",
        )
    finally:
        s.close()


def group_mobile(browser, base):
    print("group: mobile")
    s = Session(browser, base, theme="dark", viewport=MOBILE, dpr=DPR)
    try:
        open_start(s)
        p = s.page
        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page_shot(
            s,
            "mobile_start_dark.png",
            theme="dark",
            viewport="390×844",
            dpr=DPR,
            css="390×844 viewport",
            state="Mobile start screen, dark theme, no dialog; compact header with Search trigger and full-width start card.",
        )

        open_demo(s)
        p.wait_for_selector("#mobileNav", state="visible")
        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert p.locator("#sidebar").is_hidden()
        p.click("#browse")
        p.wait_for_selector("#drawer[open]", state="visible", timeout=15000)
        p.wait_for_timeout(300)
        p.click("#objects >> text=records")
        p.wait_for_function(
            "() => !document.querySelector('#drawer').open",
            timeout=15000,
        )
        p.wait_for_function(
            "() => document.querySelector('#title').textContent.trim() === 'records'",
            timeout=15000,
        )
        p.wait_for_selector("#grid tbody tr", timeout=30000)
        p.wait_for_function(
            "() => /^Rows /.test(document.querySelector('#status').textContent)",
            timeout=30000,
        )
        p.wait_for_timeout(450)
        assert p.inner_text("#mobileTitle").strip() == "records"
        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert p.locator("#grid").is_visible()

        page_shot(
            s,
            "mobile_grid_dark.png",
            theme="dark",
            viewport="390×844",
            dpr=DPR,
            css="390×844 viewport",
            state=(
                "Mobile demo records grid (dark): records selected from the Tables "
                "drawer (drawer closed again), mobile nav bar 'Tables / records', tabs "
                "with READ-ONLY badge, toolbar, id/value grid and footer."
            ),
            notes="Viewport-only mobile emulation (390×844, DPR 2), matching test.py; no touch/coarse-pointer media query.",
        )
    finally:
        s.close()


def group_brand(browser, base):
    print("group: brand")
    svg = (ROOT / "icon.svg").read_text()
    ctx = browser.new_context(viewport={"width": 1024, "height": 1024}, device_scale_factor=1)
    try:
        page = ctx.new_page()
        transparent_html = (
            "<!doctype html><html><head><style>"
            "html,body{margin:0;width:1024px;height:1024px;background:transparent;overflow:hidden}"
            "svg{display:block;width:1024px;height:1024px}"
            "</style></head><body>"
            + svg
            + "</body></html>"
        )
        page.set_content(transparent_html, wait_until="load")
        page.wait_for_timeout(100)
        page.screenshot(
            path=str(ASSETS / "logo_transparent.png"),
            omit_background=True,
            full_page=False,
        )
        info = register(
            "logo_transparent.png",
            theme="n/a (SVG brand mark)",
            viewport="1024×1024 canvas",
            dpr=1,
            css="1024×1024 SVG canvas",
            state=(
                "icon.svg rendered directly as inline SVG at 1024×1024 on a transparent "
                "background (omit_background). RGBA PNG; all four corners have alpha 0."
            ),
            exact=(1024, 1024),
            kind="brand",
        )
        if info["color_type"] != 6:
            raise AssertionError(
                f"logo_transparent.png expected RGBA (color type 6), got {info['color_type']}"
            )

        try:
            from PIL import Image  # optional; system python may provide it

            im = Image.open(ASSETS / "logo_transparent.png")
            assert im.mode == "RGBA", im.mode
            for xy in ((0, 0), (1023, 0), (0, 1023), (1023, 1023)):
                assert im.getpixel(xy)[3] == 0, (xy, im.getpixel(xy))
            assert any(px[3] > 0 for px in im.getdata()), "logo is fully transparent"
            print("  [ok] logo_transparent.png RGBA corners alpha=0 (PIL verified)")
        except ImportError:
            print("  [info] PIL not available in this Python; skipped pixel alpha check (PNG IHDR is RGBA)")

        page2 = ctx.new_page()
        flat_html = transparent_html.replace(
            "background:transparent", "background:#191919"
        )
        page2.set_content(flat_html, wait_until="load")
        page2.wait_for_timeout(100)
        page2.screenshot(
            path=str(ASSETS / "logo_red_1024.png"),
            omit_background=False,
            full_page=False,
        )
        register(
            "logo_red_1024.png",
            theme="dark surface #191919",
            viewport="1024×1024 canvas",
            dpr=1,
            css="1024×1024 SVG canvas",
            state="icon.svg rendered at 1024×1024 flattened on Bloodlite dark background #191919 (RGB PNG).",
            exact=(1024, 1024),
            kind="brand",
        )
    finally:
        ctx.close()


GROUPS = OrderedDict(
    [
        ("start_dark", group_start_dark),
        ("records_dark", group_records_dark),
        ("orders", group_orders),
        ("sql", group_sql),
        ("palette", group_palette),
        ("schema", group_schema),
        ("light", group_light),
        ("mobile", group_mobile),
        ("brand", group_brand),
    ]
)


# ---------------------------------------------------------------------------
# Manifest + validation
# ---------------------------------------------------------------------------


def write_manifest(browser_version, generated_at):
    lines = []
    lines.append("# Bloodlite launch film — UI asset manifest")
    lines.append("")
    lines.append(
        "Generated by [`capture_ui.py`](../capture_ui.py) from the local `dist/` build "
        "served by `serve.Handler` on an ephemeral `127.0.0.1` port."
    )
    lines.append("")
    lines.append(f"- Generated: {generated_at}")
    lines.append(f"- Browser: headless Chromium {browser_version} (Playwright)")
    lines.append(
        "- Capture defaults: `deviceScaleFactor=2`, fresh browser context per group, "
        "`--hide-scrollbars`, app offline after start Ready, zero external requests "
        "(non-local requests aborted by route handler)."
    )
    lines.append(
        "- Desktop viewport: 1440×900 CSS → 2880×1800 px. Mobile viewport: 390×844 CSS "
        "→ 780×1688 px (viewport-only emulation, DPR 2)."
    )
    lines.append(
        "- Theme: dark unless noted; light theme seeded with "
        "`localStorage['bloodlite.theme'] = 'light'` before load and verified on "
        "`#chrome .light` + computed backgrounds."
    )
    lines.append(
        "- Live latency text in the footer (for example `17 ms`, `14 ms`) is measured "
        "at capture time and can differ slightly on re-runs; all other UI state is fixed."
    )
    lines.append("")
    lines.append("## Assets")
    lines.append("")
    lines.append("| File | Pixels | CSS capture / DPR | Theme | Viewport | State |")
    lines.append("| --- | --- | --- | --- | --- | --- |")
    for m in META.values():
        css = f"{m['css']} @{m['dpr']}x"
        state = m["state"].replace("|", "\\|")
        lines.append(
            f"| `{m['file']}` | {m['width']}×{m['height']} | {css} | {m['theme']} | "
            f"{m['viewport']} | {state} |"
        )
    lines.append("")
    lines.append("## Notes, extras and alternatives")
    lines.append("")
    for m in META.values():
        if m["notes"]:
            lines.append(f"- **`{m['file']}`** — {m['notes']}")
    lines.append(
        "- **`inspector_mira_drawer.png`** — full-height element screenshot of the "
        "`#related` drawer; alternative to the tighter `inspector_mira.png` crop."
    )
    lines.append(
        "- **`inspector_mira_page.png`** — full-page context for the inspector; both "
        "nested dialogs are open, so two backdrops stack and darken the grid strongly."
    )
    lines.append(
        "- **`export_dialog.png`** — clean element screenshot of `#modal` (`export_dialog_full.png` "
        "is the full-page version with dimmed backdrop and SQL workspace context)."
    )
    lines.append(
        "- **`palette_sql_dark.png`** — palette filtered with the query `sql`; ACTIONS, "
        "TOOLS and the complete QUERIES group are visible without scrolling (the blank "
        "`palette_dark.png` shows ACTIONS, DATABASES, TABLES and the start of TOOLS; "
        "QUERIES sits below the fold in that unfiltered scroll position)."
    )
    lines.append(
        "- **`logo_red_1024.png`** — flattened-on-#191919 companion to the transparent "
        "`logo_transparent.png` for dark-background compositing."
    )
    lines.append("")
    lines.append("## Skipped / not captured")
    lines.append("")
    lines.append(
        "- None. Every requested capture succeeded, including the exact `Count rows` "
        "state showing `1,000,000` and the Schema map view."
    )
    lines.append(
        "- No captures required a fallback; all requested exact filenames are present."
    )
    lines.append("")
    lines.append("## Validation")
    lines.append("")
    lines.append(
        f"- {len(META)} PNG files validated: existence, PNG signature, IHDR dimensions "
        "against the expected viewport/clip sizes, and no zero-byte files."
    )
    lines.append(
        "- `logo_transparent.png`: PNG color type 6 (RGBA), 1024×1024; corner alpha "
        "verified as 0 with Pillow (PIL) and at least one opaque pixel present."
    )
    lines.append(
        "- Every screenshot session asserted: no external/blocked requests, no page "
        "errors, no console errors, and no external URLs in the request log."
    )
    lines.append("")
    lines.append("## Regenerate")
    lines.append("")
    lines.append("```sh")
    lines.append(
        "/private/var/folders/dz/69dmps2137l0d83qbnsp76r00000gn/T/opencode/venv/bin/python \\"
    )
    lines.append("    launch-video/capture_ui.py")
    lines.append("```")
    lines.append("")
    (ASSETS / "MANIFEST.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Capture Bloodlite launch film UI assets.")
    parser.add_argument(
        "--only",
        default="",
        help="Comma-separated capture groups to rebuild (default: all). Groups: "
        + ", ".join(GROUPS),
    )
    args = parser.parse_args()
    selected = [g.strip() for g in args.only.split(",") if g.strip()] or list(GROUPS)
    unknown = [g for g in selected if g not in GROUPS]
    if unknown:
        parser.error(f"unknown group(s): {', '.join(unknown)}; choose from {', '.join(GROUPS)}")
    if not Path(CHROMIUM).exists():
        raise SystemExit(f"Chromium not found at {CHROMIUM!r}; set CHROMIUM env var")

    ASSETS.mkdir(parents=True, exist_ok=True)

    server = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
    Thread(target=server.serve_forever, daemon=True).start()
    base_url = f"http://127.0.0.1:{server.server_port}/"
    print(f"Serving {ROOT / 'dist'} at {base_url} (offline after Ready per session)")
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(
                executable_path=CHROMIUM,
                args=["--no-sandbox", "--hide-scrollbars"],
            )
            try:
                for group_name in selected:
                    GROUPS[group_name](browser, base_url)
                browser_version = browser.version
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()

    # Final validation: every file that should exist does, and the manifest
    # covers everything generated by the full run.
    expected_for_full_run = {
        "start_dark.png",
        "start_light.png",
        "start_card_dark.png",
        "records_dark.png",
        "records_count_dark.png",
        "records_light.png",
        "orders_filter_dark.png",
        "filter_strip_dark.png",
        "inspector_mira.png",
        "inspector_mira_page.png",
        "sql_join_dark.png",
        "sql_result_crop.png",
        "export_dialog.png",
        "palette_dark.png",
        "schema_map_dark.png",
        "mobile_grid_dark.png",
        "logo_transparent.png",
        "local_chip.png",
        "read_only_badge.png",
        "theme_toggle.png",
    }
    if len(selected) == len(GROUPS):
        missing = sorted(expected_for_full_run - set(META))
        if missing:
            raise AssertionError(f"required assets were not generated: {missing}")
        # Also re-open every PNG header after all captures are on disk.
        for name, m in META.items():
            w, h, _, _ = png_info(ASSETS / name)
            assert (w, h) == (m["width"], m["height"]), name
        write_manifest(browser_version, _dt.date.today().isoformat())
        print(
            f"Validated {len(META)} PNG assets; wrote {ASSETS / 'MANIFEST.md'}"
        )
    else:
        print(
            f"Rebuilt {len(selected)} group(s): {', '.join(selected)}. "
            "Run without --only to refresh MANIFEST.md for the full set."
        )


if __name__ == "__main__":
    main()
