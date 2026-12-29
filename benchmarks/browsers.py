"""Separate cache-empty contexts, with offline sample and fixture after startup."""

import json
import os
from http.server import ThreadingHTTPServer
from threading import Thread

from common import F, Quiet, R, digest, env, save
from matrix import close, measure, n, stage
from playwright.sync_api import sync_playwright

d = env()
d.update(targets={}, snapshot=digest(F / "mib5.db"), viewport=[1440, 1600])
server = ThreadingHTTPServer(("127.0.0.1", 0), Quiet)
Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/"
if os.getenv("ONLY_WEBKIT"):
    d = json.load(open(R / "browsers.json"))
with sync_playwright() as pw:
    for label, kind, path in [
        (
            "Chrome",
            "chromium",
            os.getenv("GOOGLE_CHROME", "/tmp/chrome-test/opt/google/chrome/chrome"),
        ),
        (
            "Edge",
            "chromium",
            os.getenv("EDGE", "/tmp/edge-test/opt/microsoft/msedge/msedge"),
        ),
        ("Firefox", "firefox", None),
        ("WebKit", "webkit", None),
    ]:
        if os.getenv("ONLY_WEBKIT") and label != "WebKit":
            continue
        target = d["targets"][label] = dict(samples=[], errors=[])
        br = None
        try:
            settings = dict(executable_path=path)
            if kind == "webkit":
                settings["env"] = dict(
                    os.environ,
                    LD_LIBRARY_PATH=os.getenv(
                        "WEBKIT_LIBS", "/tmp/edge-test/usr/lib/x86_64-linux-gnu"
                    ),
                )
            br = getattr(pw, kind).launch(**settings)
            target["version"] = br.version
            for i in range(-1, n):
                ctx = br.new_context(viewport=dict(width=1440, height=1600))
                p = ctx.new_page()
                p.set_default_timeout(9000)
                logs = []
                p.on("pageerror", lambda e: logs.append(str(e)[:120]))
                try:
                    p.add_init_script("""new MutationObserver((_,observer)=>{
       if(document.querySelector('#open:enabled')){window.firstReady=performance.now();observer.disconnect()}
      }).observe(document,{subtree:true,attributes:true,attributeFilter:['disabled']})""")
                    p.goto(url)
                    p.wait_for_selector("#demo:enabled")
                    startup = p.evaluate("window.firstReady")
                    ctx.set_offline(True)
                    p.click("#demo")
                    p.wait_for_selector('td:text-is("Mira Shah")')
                    p.click("#sql")
                    p.click("#run")
                    p.wait_for_selector('td:text-is("3749")')
                    p.evaluate(close)
                    stage(p, F / "mib5.db")
                    result = p.evaluate(measure)
                    if result["rows"] != 100 or logs:
                        raise ValueError([result, logs])
                    target["samples"].append(dict(i=i, ready=startup, **result))
                except Exception as err:
                    target["errors"].append([i, str(err)[:250], logs])
                    if i == -1:
                        break
                finally:
                    ctx.close()
                save("browsers", d)
        except Exception as err:
            target["errors"].append(str(err)[:500])
        finally:
            if br:
                br.close()
            save("browsers", d)
            print(
                label, len(target["samples"]), str(target["errors"])[:160], flush=True
            )
server.shutdown()
