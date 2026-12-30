"""Offline grid and compact navigation regressions against the production build."""

import sqlite3
import tempfile
from pathlib import Path
from common import browser

with browser() as (_, p, url), tempfile.TemporaryDirectory() as directory:
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.add_init_script(
        "Object.defineProperty(navigator,'clipboard',{value:{writeText:async t=>window.copied=t}})"
    )
    file = Path(directory) / "coordinates.db"
    db = sqlite3.connect(file)
    db.execute(
        "CREATE TABLE coords(" + ",".join(f"c{i} INTEGER" for i in range(100)) + ")"
    )
    db.executemany(
        "INSERT INTO coords VALUES(" + ",".join("?" * 100) + ")",
        [list(range(i, i + 100)) for i in range(0, 10000, 100)],
    )
    db.commit()
    db.close()
    p.set_default_timeout(4000)
    p.goto(url)
    p.wait_for_selector("#open:enabled")
    p.context.set_offline(True)
    p.set_input_files("#picker", file)
    p.click('tr[data-index="0"] td[data-col="1"]')
    key = p.keyboard.press
    key("Shift+End")
    assert p.evaluate("document.activeElement.textContent") == "99"
    key("Control+c")
    assert p.evaluate("window.copied") == "\t".join(map(str, range(100)))
    key("Home")
    key("PageDown")
    key("Control+c")
    assert p.evaluate("window.copied") == "1000"
    p.evaluate("document.querySelector('#grid').scrollTo(1e6,1e6)")
    assert p.inner_text('tr[data-index="99"] td[data-col="100"]') == "9999"
    assert p.locator("#grid td").count() < 900
    p.click("#file")
    p.click("text=Close database")
    p.set_viewport_size(dict(width=375, height=667))
    p.click("#demo")
    p.wait_for_selector("td:text-is('Mira Shah')")
    p.click("#browse")
    p.fill("#search", "orders")
    key("Enter")
    p.wait_for_selector("#drawer", state="hidden")
    assert p.inner_text("#mobileTitle") == "orders"
    p.click("#sql")
    p.click("#run")
    p.wait_for_selector("#grid td")
    for w, h in [(375, 667), (320, 568)]:
        p.set_viewport_size(dict(width=w, height=h))
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        p.click("#fold")
        assert not p.is_visible("#query")
        p.click("#fold")
        assert p.is_visible("#query")
    p.click("#browse")
    p.set_viewport_size(dict(width=1100, height=720))
    p.wait_for_selector("#app>#sidebar")
    assert not p.is_visible("#drawer")
    assert not errors, errors
    print(
        "Offline coordinate, keyboard, clipboard and responsive navigation checks passed"
    )
