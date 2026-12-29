"""Separate profiling sessions. Sample only descendants of the benchmark driver."""

import threading
import time
from threading import Thread

from common import F, browser, digest, env, save, tree
from matrix import close, measure, stage

d = env()
d.update(fixture=digest(F / "mib5.db"), profiles=[], errors=[])


def sample():
    t = time.monotonic()
    info = tree()
    info["t"] = t
    return info


def run(label, fn, operations=1):
    snaps = [sample()]
    stopped = threading.Event()

    def poll():
        while not stopped.wait(0.075):
            snaps.append(sample())

    th = Thread(target=poll)
    th.start()
    t = time.monotonic()
    try:
        fn()
    finally:
        duration = time.monotonic() - t
        stopped.set()
        th.join()
        snaps.append(sample())
        intervals = [
            (b["cpu_s"] - a["cpu_s"]) / (b["t"] - a["t"]) * 50
            for a, b in zip(snaps, snaps[1:])
            if b["t"] - a["t"] >= 0.05 and b["cpu_s"] >= a["cpu_s"]
        ]
        cpu = snaps[-1]["cpu_s"] - snaps[0]["cpu_s"]
        peak = max(s["pss"] for s in snaps)
        after = dev.send("Memory.getDOMCounters")
        heap = dev.send("Runtime.getHeapUsage")
        row = dict(
            label=label,
            count=operations,
            seconds=duration,
            samples=snaps,
            peak_pss=peak,
            incremental=peak - d["baseline"]["pss"],
            cpu_s_op=cpu / operations,
            percent=cpu * 50 / (snaps[-1]["t"] - snaps[0]["t"]),
            peak_percent=max(intervals, default=None),
            dom=after,
            heap=heap,
            workers=len(p.workers),
        )
        if label == "open5":
            row["amplification"] = row["incremental"] / (F / "mib5.db").stat().st_size
        d["profiles"].append(row)
        save("resources", d)


def repeat(action, k=30):
    for _ in range(k):
        p.evaluate("a=>work(a)", action)


def filter_action(action):
    for _ in range(30):
        p.evaluate("a=>work(a)", action)
        p.evaluate("work('clear')")


def load(name):
    stage(p, F / (name + ".db"))
    run("open" + name[3:], lambda: p.evaluate(measure))


def export():
    for _ in range(30):
        p.wait_for_timeout(180)
        p.click("#export")
        with p.expect_download() as file:
            p.locator("#content button").first.click()
        file.value.delete()


with browser() as (br, p, url):
    dev = p.context.new_cdp_session(p)
    p.add_init_script(path="benchmarks/ui.js")
    p.wait_for_timeout(500)
    d["baseline"] = sample()
    run("startup", lambda: (p.goto(url), p.wait_for_selector("#demo:enabled")))
    p.context.set_offline(True)
    run("idle", lambda: p.wait_for_timeout(10000))
    load("mib1")
    p.evaluate(close)
    p.wait_for_timeout(300)
    load("mib5")
    run("browse", lambda: repeat("switch"), 30)
    p.evaluate("work('selectOrders')")
    run("indexed_and_clear", lambda: filter_action("lookup"), 30)
    run("scan_and_clear", lambda: filter_action("scan"), 30)
    run("sort", lambda: repeat("sort"), 30)
    run(
        "scroll",
        lambda: p.evaluate("scrollTrial([10000,false])")
        if p.evaluate(
            "document.querySelector('#grid').scrollWidth>document.querySelector('#grid').clientWidth"
        )
        else p.evaluate(
            """async()=>{const a=document.querySelector('#grid'),s=performance.now();while(performance.now()-s<10000){a.scrollTop=(1+Math.sin(performance.now()/500))*1000;await new Promise(requestAnimationFrame)}}"""
        ),
    )
    p.evaluate(close)
    run("closed", lambda: p.wait_for_timeout(1000))
    p.click("#demo")
    p.wait_for_selector("tbody tr")
    p.click("#sql")
    run("join", lambda: repeat("join"), 30)
    p.evaluate(close)
    stage(p, F / "export5000.db")
    p.evaluate(measure)
    run("export", export, 30)
    p.evaluate(close)
    tab = p.context.new_page()
    tab.bring_to_front()
    d["hidden"] = p.evaluate("document.hidden")
    run("background_attempt", lambda: p.wait_for_timeout(10000))
    tab.close()
