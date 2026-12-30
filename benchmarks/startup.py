"""Matched loopback cold/warm pairs. Build bytes are served unchanged."""

import gzip
import mimetypes
import os
import sys
from pathlib import Path

import brotli
from common import Quiet, browser, env, save

n = int(os.getenv("N", 30))
name = sys.argv[1]
d = env()
d.update(
    conditions="loopback gzip, no latency shaping, fresh incognito context per pair; immutable assets, no-cache HTML",
    samples=[],
    files={},
    errors=[],
)
shaped = os.getenv("SHAPED") == "1"
if shaped:
    d["conditions"] = d["conditions"].replace(
        "no latency shaping", "CDP emulation 50 Mbps each way, latency 40 ms"
    )
files = {}
for p in Path("dist").rglob("*"):
    if not p.is_file() or p.name == "_headers":
        continue
    raw = p.read_bytes()
    data = gzip.compress(raw, compresslevel=9, mtime=0)
    files["/" + str(p.relative_to("dist"))] = (data, mimetypes.guess_type(p)[0])
    d["files"][str(p)] = [len(raw), len(data), len(brotli.compress(raw, quality=9))]
files["/"] = files["/index.html"]


class Static(Quiet):
    def do_GET(self):
        if self.path not in files:
            return self.send_error(404)
        data, mime = files[self.path]
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(data)))
        if self.path.startswith("/assets/"):
            self.send_header("Cache-Control", "public, max-age=31536000, immutable")
        self.end_headers()
        self.wfile.write(data)

    def end_headers(self):
        if self.path.startswith("/assets/"):
            from http.server import SimpleHTTPRequestHandler

            SimpleHTTPRequestHandler.end_headers(self)
        else:
            super().end_headers()


with browser(Static) as (br, _, url):
    for i in range(-1, n):
        ctx = br.new_context(viewport=dict(width=1440, height=900))
        page = ctx.new_page()
        page.set_default_timeout(10000)
        cdp = ctx.new_cdp_session(page)
        cdp.send("Network.enable")
        if shaped:
            cdp.send(
                "Network.emulateNetworkConditions",
                dict(
                    offline=False,
                    latency=40,
                    downloadThroughput=6250000,
                    uploadThroughput=6250000,
                ),
            )
        net = {}
        cdp.on(
            "Network.responseReceived",
            lambda r: net.update(
                {
                    r["requestId"]: dict(
                        url=r["response"]["url"].replace(url, ""),
                        cache=r["response"].get("fromDiskCache", False),
                        type=r["type"],
                    )
                }
            ),
        )
        cdp.on(
            "Network.loadingFinished",
            lambda r: net.get(r["requestId"], {}).update(bytes=r["encodedDataLength"]),
        )
        page.add_init_script("""let obs=new MutationObserver(()=>{
   if(!document.getElementById('open')?.disabled&&document.getElementById('open')){
    window.readyAt=performance.now();obs.disconnect()
   }
  });obs.observe(document,{subtree:true,attributes:true,attributeFilter:['disabled']})""")
        try:
            for phase in ["cold", "warm"]:
                net.clear()
                page.goto(url)
                page.wait_for_selector("#open:enabled")
                row = page.evaluate("""()=>{const nav=performance.getEntriesByType('navigation')[0], js=performance.getEntriesByType('resource').find(r=>r.name.endsWith('.js'))
     return {ready:readyAt,fcp:performance.getEntriesByName('first-contentful-paint')[0]?.startTime,response:nav.responseEnd,js_end:js.responseEnd,after_js:readyAt-js.responseEnd,cache_js:js.transferSize===0}}""")
                http = [r for r in net.values() if not r["url"].startswith("blob:")]
                row.update(
                    phase=phase,
                    i=i,
                    http=http,
                    transfer=sum(r.get("bytes", 0) for r in http),
                    requests=sum(r.get("bytes", 0) > 0 for r in http),
                )
                d["samples"].append(row)
        except Exception as e:
            d["errors"].append([i, str(e)[:300]])
        finally:
            ctx.close()
        save(name, d)
