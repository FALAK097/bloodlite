from common import F, browser, digest, env, save
from matrix import close, measure, n, preload, stage

d = env()
d.update(samples=[], fixture=digest(F / "mib5.db"), errors=[])
with browser() as (_, p, url):
    p.add_init_script(path="benchmarks/probe.js")
    p.on("pageerror", lambda e: print(str(e)[:250], flush=True))
    p.on("dialog", lambda dialog: dialog.accept())
    for i in range(-1, n):
        row = {"i": i}
        try:
            p.goto(url)
            p.wait_for_selector("#demo:enabled")
            stage(p, F / "mib5.db")
            row["open"] = p.evaluate(measure)
            row["open"]["probe"] = p.evaluate("structuredClone(probe)")
            p.evaluate("probe.replies=[];probe.tasks=[]")
            for method in ["replacement", "reopen"]:
                if method == "reopen":
                    p.evaluate(close)
                p.evaluate(preload)
                row[method] = p.evaluate(measure)
                row[method]["probe"] = p.evaluate("structuredClone(probe)")
                p.evaluate("probe.replies=[];probe.tasks=[]")
            p.evaluate(close)
            stage(p, F / "mib1.db")
            row["small"] = p.evaluate(measure)
            row["small"]["probe"] = p.evaluate("structuredClone(probe)")
            p.evaluate(close)
            p.evaluate("probe.replies=[];probe.tasks=[]")
            p.set_input_files(
                "#picker",
                dict(
                    name="invalid.db",
                    mimeType="application/octet-stream",
                    buffer=b"head",
                ),
            )
            p.wait_for_selector("#modal[open]")
            p.evaluate(close)
            p.evaluate("probe.replies=[];probe.tasks=[]")
            p.set_input_files(
                "#picker",
                dict(
                    name="oversize.db",
                    mimeType="application/octet-stream",
                    buffer=bytes(16777217),
                ),
            )
            p.wait_for_selector("#modal[open]")
            row["reject"] = p.evaluate("structuredClone(probe.replies)")
            assert row["reject"][-1]["readBytes"] == 100
            d["samples"].append(row)
        except Exception as e:
            d["errors"].append([i, str(e)[:300]])
            print(d["errors"][-1], flush=True)
            if i < 0:
                raise
        finally:
            save("phases", d)
