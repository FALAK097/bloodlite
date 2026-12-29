import time

from common import browser, digest, env, save, tree

d = env()
with browser() as (_, page, url):
    d["baseline"] = tree()
    page.goto(url)
    page.wait_for_selector("#demo:enabled")
    page.click("#demo")
    page.wait_for_selector("tbody tr")
    d["fixture"] = {"bookshop": digest("bookshop.db")}
    d["samples"] = []
    start = time.monotonic()
    for i in range(31):
        time.sleep(max(0, start + 60 * i - time.monotonic()))
        d["samples"].append(
            dict(t=time.monotonic() - start, **tree(), workers=len(page.workers))
        )
        save("idle", d)
