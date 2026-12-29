import csv
import hashlib
import io
import json
import sqlite3
import time

from common import F, browser, digest, env, save
from generate import generate
from matrix import close, measure, n, stage

d = env()
d.update(cases={}, errors=[])


def validate(raw, kind, rows):
    if kind == "json":
        data = json.loads(raw)
        assert data["columns"] == ["id", "value", "n"]
        for x, (i, v, j) in zip(data["rows"], rows, strict=True):
            assert x == [
                {"integer": str(i)},
                {"null": True} if v is None else {"text": v},
                {"integer": str(j)},
            ]
    else:
        csvrows = csv.reader(io.StringIO(raw.decode(), newline=""))
        assert next(csvrows) == ["id", "value", "n"]
        for x, (i, v, j) in zip(csvrows, rows, strict=True):
            expected = v or ""
            if expected and (
                expected[0] in "@+-="
                or ord(expected[0]) >= 127
                or expected[0].isspace()
            ):
                expected = "'" + expected
            assert x == [str(i), expected, str(j)]


with browser() as (_, p, url):
    p.add_init_script(path="benchmarks/probe.js")
    p.goto(url)
    p.wait_for_selector("#demo:enabled")
    p.context.set_offline(True)
    downloads = []
    p.on("download", lambda x: downloads.append(x))
    for count in [1000, 5000, 10000, 100000]:
        file = F / f"export{count}.db"
        clean = not file.exists()
        if clean:
            generate("export" + str(count))
        result = d["cases"][count] = dict(
            hash=digest(file), bytes=file.stat().st_size, samples=[]
        )
        db = sqlite3.connect(f"file:{file}?mode=ro", uri=True)
        rows = db.execute("SELECT * FROM records ORDER BY id LIMIT 5000").fetchall()
        db.close()
        try:
            stage(p, file)
            assert p.evaluate(measure)["rows"] == 100
            for i in range(-1, n):
                for kind in ["csv", "json"] if i % 2 else ["json", "csv"]:
                    p.evaluate("document.querySelector('#export').click()")
                    # Chromium drops bursts of automatic downloads. Pace explicit user clicks outside the timer.
                    if count <= 5000:
                        p.wait_for_timeout(180)
                    trigger = p.locator("#content button").nth(int(kind == "csv"))
                    start = time.perf_counter()
                    js = f"document.querySelectorAll('#content button')[{int(kind == 'csv')}].click()"
                    sample = dict(i=i, kind=kind)
                    if count > 5000:
                        before = len(downloads)
                        p.evaluate(js)
                        p.wait_for_selector(
                            '#modal[open] h2:text-is("Export unavailable")'
                        )
                        sample["denied"] = (time.perf_counter() - start) * 1000
                        assert before == len(downloads)
                        p.evaluate("document.querySelector('#modal').close()")
                    else:
                        with p.expect_download() as dl:
                            trigger.click()
                        path = dl.value.path()
                        ms = (time.perf_counter() - start) * 1000
                        raw = path.read_bytes()
                        validate(raw, kind, rows)
                        dl.value.delete()
                        sample.update(
                            total=ms,
                            bytes=len(raw),
                            rows_s=count * 1000 / ms,
                            mib_s=len(raw) * 1000 / ms / 2**20,
                            sha256=hashlib.sha256(raw).hexdigest(),
                        )
                    sample["worker"] = p.evaluate("probe.replies.at(-1)")
                    result["samples"].append(sample)
        except Exception as e:
            d["errors"].append([count, str(e)[:300]])
            print(d["errors"][-1], flush=True)
        finally:
            p.evaluate(close)
            result["unchanged"] = result["hash"] == digest(file)
            if clean:
                file.unlink()
            save("export", d)
