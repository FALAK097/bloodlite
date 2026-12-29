"""Generate, validate and exercise one on-disk fixture at a time, including oversized inputs."""

import json
import os
import statistics
import sys
import threading
from threading import Thread

from common import F, R, browser, digest, env, save, stamp, tree
from generate import generate, names

n = int(os.getenv("N", 30))
d = env()
d.update(cases={}, iterations=n, viewport=[1440, 1600])


class Sample:
    def __enter__(self):
        self.data = [tree()]
        self.done = threading.Event()

        def poll():
            while not self.done.wait(0.012):
                self.data.append(tree())

        self.th = Thread(target=poll)
        self.th.start()
        return self

    def __exit__(self, *args):
        self.done.set()
        self.th.join()
        self.data.append(tree())


preload = """() => {
 const f=window.benchFile
 if(!f)throw Error('file missing')
 const dt=new DataTransfer();dt.items.add(f)
 document.querySelector('#picker').files=dt.files
}"""
measure = """async () => {
 const $=s=>document.querySelector(s)
 const frame=()=>new Promise(requestAnimationFrame)
 const start=performance.now()
 $('#picker').dispatchEvent(new Event('change'))
 let catalog=null
 while(true){
  if(catalog===null && $('#objects button'))catalog=performance.now()-start
  const done=$('#modal').open||$('#grid tbody tr')||$('#grid p')||$('#status').textContent.includes('simple tables')
  if(done){
   const dom=performance.now()-start
   await frame();await frame()
   const end=performance.now()
   const row=$('tbody tr:nth-child(40)')
   return {dom,catalog,paint:end-start,visible40:!!row&&row.getBoundingClientRect().bottom<innerHeight,
      rows:document.querySelectorAll('#grid tbody tr').length,
      outcome:$('#modal').open?$('#content').innerText:$('#grid p')?.innerText||($('#grid tr')?'rows':$('#status').textContent)}
  }
  if(performance.now()-start>7500)throw Error('timeout')
  await frame()
 }
}"""
close = """() => {
 if(document.querySelector('#modal').open)document.querySelector('#modal').close()
 if(!document.querySelector('#app').hidden){
 document.querySelector('#file').click();document.querySelector('#content button:last-child').click()}
}"""


def stage(p, f):
    p.evaluate(
        """()=>{window.benchFile=null;document.querySelector('#picker').addEventListener('change',e=>{window.benchFile=e.target.files[0];e.stopImmediatePropagation()},{once:true,capture:true})}"""
    )
    p.set_input_files("#picker", str(f.absolute()), timeout=30000)
    p.evaluate(preload)


if __name__ == "__main__":
    with browser() as (_, p, url):
        p.set_viewport_size(dict(width=1440, height=1600))
        d["blank"] = tree()
        p.goto(url)
        p.wait_for_selector("#open:enabled")
        d["ready"] = tree()
        p.context.set_offline(True)
        for name in sys.argv[1:] or names:
            f = F / (name + ".db")
            fresh = not f.exists()
            item = d["cases"][name] = {"start": stamp(), "samples": []}
            try:
                if fresh:
                    item["fixture"] = generate(name)
                else:
                    info = json.load(open(R / "fixtures.json"))[name]
                    assert info["sha256"] == digest(f)
                    item["fixture"] = info
                stage(p, f)
                for i in range(-1, n):
                    p.evaluate(preload)
                    result = p.evaluate(measure)
                    item["samples"].append(dict(i=i, **result))
                    p.evaluate(close)
                p.wait_for_timeout(150)
                p.evaluate(preload)
                with Sample() as sm:
                    item["instrumented"] = p.evaluate(measure)
                item["memory"] = sm.data
                item["peak_delta"] = max(x["pss"] for x in sm.data) - sm.data[0]["pss"]
                p.evaluate(close)
                p.evaluate("window.benchFile=null")
                item["unchanged"] = digest(f) == item["fixture"]["sha256"]
                print(
                    name,
                    item["fixture"]["bytes"],
                    result["outcome"][:44],
                    round(
                        statistics.median(r["paint"] for r in item["samples"][1:]), 1
                    ),
                    flush=True,
                )
            except Exception as ex:
                item["error"] = str(ex)[:400]
                print(name, item["error"], flush=True)
                p.evaluate(close)
            finally:
                item["end"] = stamp()
                save("matrix", d)
                if fresh and f.exists() and os.getenv("KEEP") != "1":
                    f.unlink()
