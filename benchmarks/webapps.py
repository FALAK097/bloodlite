"""Measure only public landing pages. No database is supplied."""

import hashlib
import os
import time

from common import browser, env, save, stamp

d = env()
d["network"] = "public HTTPS via host network, no throttling"
d["sites"] = {}
with browser() as (br, _, _):
    stopped = set()
    for i in range(-1, int(os.getenv("N", 30))):
        for url in ["https://sqliteviewer.app/", "https://www.sqliteview.com/"][
            :: 1 if i % 2 else -1
        ]:
            if url in stopped:
                continue
            records = d["sites"].setdefault(url, [])
            ctx = br.new_context(viewport=dict(width=1440, height=900))
            p = ctx.new_page()
            c = ctx.new_cdp_session(p)
            c.send("Network.enable")
            net = {}
            c.on(
                "Network.responseReceived",
                lambda r: net.update(
                    {
                        r["requestId"]: dict(
                            type=r["type"],
                            mime=r["response"]["mimeType"],
                            status=r["response"]["status"],
                            host=r["response"]["url"].split("/")[2]
                            if "://" in r["response"]["url"]
                            else "internal",
                            etag=hashlib.sha256(
                                str(r["response"]["headers"].get("etag")).encode()
                            ).hexdigest()[:12],
                        )
                    }
                ),
            )
            c.on(
                "Network.loadingFinished",
                lambda r: net.get(r["requestId"], {}).update(
                    bytes=r["encodedDataLength"]
                ),
            )
            for state in ["cold", "repeat"]:
                net.clear()
                row = dict(phase=state, i=i, utc=stamp())
                records.append(row)
                try:
                    response = p.goto(url, timeout=20000, wait_until="domcontentloaded")
                    row["status"] = response.status
                    if response.status != 200:
                        raise ValueError("HTTP " + str(response.status))
                    p.wait_for_load_state("load", timeout=15000)
                    p.wait_for_timeout(2000)
                    row.update(
                        p.evaluate(
                            """()=>({title:document.title,load:performance.getEntriesByType('navigation')[0].loadEventEnd,fcp:performance.getEntriesByName('first-contentful-paint')[0]?.startTime,inputs:document.querySelectorAll('input[type=file]').length})"""
                        )
                    )
                    row["resources"] = list(net.values())
                    row["transfer"] = sum(r.get("bytes", 0) for r in net.values())
                    row["requests"] = sum(r.get("bytes", 0) > 0 for r in net.values())
                    for key in ["Script", "application/wasm"]:
                        row[key] = sum(
                            r.get("bytes", 0)
                            for r in net.values()
                            if key in (r["mime"], r["type"])
                        )
                    if "Just a moment" in row["title"]:
                        raise ValueError("challenge")
                except Exception as e:
                    row["error"] = str(e)[:200]
                    break
            ctx.close()
            save("webapps", d)
            if "error" in row:
                stopped.add(url)
            time.sleep(1)
