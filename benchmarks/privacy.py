"""Black-box egress and storage regression test, with no product instrumentation."""

import json
import sqlite3
import uuid

from common import F, browser, digest, env, save

d = env()
d.update(sessions=[])


def check(offline):
    with browser() as (_, p, url):
        marker = "canary" + uuid.uuid4().hex
        file = F / (marker + ".sqlite")
        db = sqlite3.connect(file)
        db.execute(
            "CREATE TABLE " + marker + "(id INTEGER PRIMARY KEY, name TEXT, note TEXT)"
        )
        db.executemany(
            "insert into " + marker + " values(?,?,?)",
            [
                (1, marker, None),
                (2, '<img src="https://invalid.example/' + marker + '">', "@value"),
            ],
        )
        db.commit()
        db.close()
        phase = "boot"
        logs = []
        seen = []

        def request(r):
            if r.url.startswith("blob:"):
                return
            entry = dict(
                phase=phase,
                url=r.url.replace(url, "/"),
                method=r.method,
                body=len(r.post_data_buffer or b""),
                third_party=not r.url.startswith(url),
            )
            seen.append(entry)
            logs.extend([r.url, str(r.headers), str(r.post_data_buffer)])

        p.context.on("request", request)
        p.on("console", lambda m: logs.append(m.text))
        p.on("pageerror", lambda e: logs.append(str(e)))
        p.on("framenavigated", lambda f: logs.append(f.url))
        result = dict(
            offline=offline,
            sha256=digest(file),
            size=file.stat().st_size,
            requests=seen,
            storage={},
            actions=[],
        )
        d["sessions"].append(result)

        def storage():
            values = p.evaluate("""async()=>({
     local:Object.keys(localStorage),session:Object.keys(sessionStorage),
     indexedDB:(await indexedDB.databases()).map(d=>d.name),
     cache:await caches.keys(),workers:(await navigator.serviceWorker.getRegistrations()).length,
     opfs:await (async()=>{let names=[];for await(const key of (await navigator.storage.getDirectory()).keys())names.push(key);return names})()
   })""")
            values["cookies"] = [c["name"] for c in p.context.cookies()]
            result["storage"][phase] = values
            logs.append(str(values))

        try:
            p.goto(url)
            p.wait_for_selector("#demo:enabled")
            storage()
            p.context.set_offline(offline)
            phase = "open"
            p.set_input_files("#picker", file.absolute())
            p.wait_for_selector("tbody tr:nth-child(2)")
            storage()
            phase = "filter"
            p.fill("#search", marker)
            p.click("#filter")
            p.select_option("#field", "name")
            p.fill("#value", marker)
            p.click("#apply")
            p.wait_for_selector("tbody tr:only-child")
            assert marker in p.inner_text("#grid")
            phase = "sort"
            p.click("thead th:nth-child(2) button")
            p.wait_for_selector('th[aria-sort="ascending"]')
            phase = "export"
            p.click("#export")
            with p.expect_download() as dl:
                p.click('button:text-is("Typed JSON")')
            assert (
                json.loads(dl.value.path().read_text())["rows"][0][1]["text"] == marker
            )
            phase = "sql"
            p.click("#sql")
            p.fill("#query", "SELECT name FROM " + marker + " WHERE id = 1")
            p.click("#run")
            p.wait_for_selector("tbody tr:only-child")
            assert marker in p.inner_text("#grid")
            phase = "close"
            p.click("#file")
            p.click("text=Close database")
            assert marker not in p.content()
            storage()
            phase = "join"
            p.click("#demo")
            p.click("#sql")
            p.click("#run")
            p.wait_for_selector('td:text-is("3749")')
            phase = "replace"
            p.on("dialog", lambda dialog: dialog.accept())
            p.set_input_files("#picker", file.absolute())
            p.wait_for_selector("tbody tr:nth-child(2)")
            phase = "error"
            p.set_input_files(
                "#picker",
                dict(
                    name=marker + ".db",
                    mimeType="application/octet-stream",
                    buffer=marker.encode(),
                ),
            )
            p.wait_for_selector("#modal[open]")
            p.wait_for_timeout(250)
            storage()
            result.update(
                actions=[
                    "open",
                    "search",
                    "filter",
                    "sort",
                    "JSON download",
                    "close",
                    "fixed join",
                    "replace",
                    "invalid header",
                ],
                unchanged=digest(file) == result["sha256"],
                marker_in_logs=any(marker in s for s in logs),
                events=len(logs),
                workers_remaining=len(p.workers),
            )
        finally:
            save("privacy", d)
            file.unlink()
        assert all(
            r["phase"] == "boot" and not r["body"] and not r["third_party"]
            for r in seen
        )
        assert not any(any(x.values()) for x in result["storage"].values())
        assert (
            result["unchanged"]
            and not result["marker_in_logs"]
            and not result["workers_remaining"]
        )


for offline in [False, True]:
    check(offline)
