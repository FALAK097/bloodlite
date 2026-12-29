"""Browser UI latency and separate profiling passes for scrolling and stress."""

import os
import sys
import time

from common import F, browser, digest, env, save, tree
from matrix import close, measure, n, preload, stage

d = env()
d.update(
    samples=[],
    errors=[],
    fixtures={k: digest(F / (k + ".db")) for k in ["mib5", "wide50"]},
    bookshop=digest("bookshop.db"),
)
mode = sys.argv[1]


def action(name):
    return p.evaluate("a=>window.work(a)", name)


def run(actions):
    row = {}
    for name in actions.split():
        if name == "dismiss":
            p.evaluate(
                "document.querySelectorAll('dialog[open]').forEach(x=>x.close())"
            )
        elif name == "exit":
            p.evaluate(
                "document.querySelector('#related').close();document.querySelector('#record').close()"
            )
        elif name == "resetSearch":
            p.evaluate(
                "const e=document.querySelector('#search');e.value='';e.dispatchEvent(new Event('input'))"
            )
        else:
            row[name] = action(name)
    return row


def metrics():
    return {
        v["name"]: v["value"]
        for v in dev.send("Performance.getMetrics")["metrics"]
        if v["name"]
        in [
            "LayoutDuration",
            "RecalcStyleDuration",
            "TaskDuration",
            "JSHeapUsedSize",
            "Nodes",
            "Documents",
            "JSEventListeners",
        ]
    }


def summary(label):
    s = tree()
    s.update(
        time=time.monotonic(),
        label=label,
        workers=len(p.workers),
        dom=dev.send("Memory.getDOMCounters"),
        metrics=metrics(),
    )
    d.setdefault("memory", []).append(s)


def load(name):
    stage(p, F / (name + ".db"))
    x = p.evaluate(measure)
    assert x["outcome"] == "rows", x


def demo():
    p.click("#demo")
    p.wait_for_selector("tbody tr")


def task(label, iterations):
    for i in range(0, iterations, 100):
        result = p.evaluate(
            """async ([label,count])=>{
   const $=s=>document.querySelector(s),click=s=>$(s).click()
   const t=performance.now()
   const wait=()=>new Promise((resolve,reject)=>{
     const end=performance.now()+5000
     function check(){if($('tbody tr'))resolve();else if(performance.now()>end)reject(Error('timeout'));else requestAnimationFrame(check)}
     check()
   })
   for(let i=0;i<count;i++){
    if(label==='switch'){click('#objects button:not(.active)');await wait()}
    if(label==='query'){click('#run');await wait();if(!$('#grid').textContent.includes('3749'))throw Error('wrong result')}
    if(label==='inspect'){
     $('tbody td:nth-child(2)').dispatchEvent(new MouseEvent('dblclick',{bubbles:true}))
     if(!$('#record').open)throw Error('no record')
     $('#record').close()
     if(i%10===0)await new Promise(requestAnimationFrame)
    }
    if(label==='filter'){
     click('#filter');$('#value').value='17';click('#apply');await wait()
     if(document.querySelectorAll('tbody tr').length!==1)throw Error('bad filter')
     click('#clear');await wait()
    }
   }
   return performance.now()-t
  }""",
            [label, min(100, iterations - i)],
        )
        d["samples"].append(
            dict(label=label, ms=result, count=min(100, iterations - i))
        )
        summary(label + str(i + 100))
        save(mode, d)


with browser() as (_, p, url):
    dev = p.context.new_cdp_session(p)
    dev.send("Performance.enable")
    p.add_init_script(path="benchmarks/ui.js")
    summary("blank")
    p.goto(url)
    p.wait_for_selector("#demo:enabled")
    p.context.set_offline(True)
    summary("ready")
    if mode == "ui":
        demo()
        for i in range(-1, n):
            try:
                r = run(
                    "selectOrders inspect related exit column palette dismiss theme search resetSearch sql join data switch"
                )
                d["samples"].append(dict(i=i, demo=r))
            except Exception as e:
                d["errors"].append([i, str(e)[:200]])
                save(mode, d)
                raise
        p.evaluate(close)
        load("mib5")
        action("selectOrders")
        for row in d["samples"]:
            row["data"] = run("lookup clear scan clear sort")
            save(mode, d)
    elif mode == "scroll":
        load("wide50")
        p.evaluate(
            """()=>{window.longTasks=[];new PerformanceObserver(list=>longTasks.push(...list.getEntries().map(r=>[r.startTime,r.duration]))).observe({type:'longtask'})}"""
        )
        d["cadence"] = p.evaluate(
            """async()=>{let prev=await new Promise(requestAnimationFrame),a=[];for(let i=0;i<120;i++){const t=await new Promise(requestAnimationFrame);a.push(t-prev);prev=t}return a}"""
        )
        for i in range(-1, n + 1):
            rapid = i == n
            duration = 1000 if i < 0 else 30000 if rapid else 10000
            if os.getenv("SHORT"):
                duration = 1000
            start = tree()
            m = metrics()
            p.evaluate("longTasks.length=0")
            result = p.evaluate("a=>scrollTrial(a)", [duration, rapid])
            finish = tree()
            result.update(
                i=i,
                rapid=rapid,
                before=m,
                after=metrics(),
                process_start=start,
                process_end=finish,
                longTasks=p.evaluate("longTasks"),
            )
            d["samples"].append(result)
            save(mode, d)
    elif mode == "stress":
        demo()
        task("switch", 1000)
        task("inspect", 500)
        task("filter", 100)
        action("sql")
        task("query", 1000)
        p.evaluate(close)
        summary("closed")
        p.wait_for_timeout(1000)
        summary("settled")
        dev.send("HeapProfiler.collectGarbage")
        summary("after forced GC")
        d["detached"] = len(dev.send("DOM.getDetachedDomNodes")["detachedNodes"])
    elif mode == "cycles":
        p.on("dialog", lambda dialog: dialog.accept())
        stage(p, F / "mib5.db")
        for i in range(20):
            p.evaluate(preload)
            v = p.evaluate(measure)
            assert v["outcome"] == "rows"
            summary("open" + str(i))
            p.evaluate(close)
            p.wait_for_timeout(150)
            summary("close" + str(i))
            save(mode, d)
        for i in range(20):
            p.evaluate(preload)
            v = p.evaluate(measure)
            assert v["outcome"] == "rows"
            summary("replace" + str(i))
        p.evaluate(close)
        p.evaluate("window.benchFile=null")
        p.wait_for_timeout(500)
        summary("settled")
        dev.send("HeapProfiler.collectGarbage")
        summary("after forced GC")
        d["detached"] = len(dev.send("DOM.getDetachedDomNodes")["detachedNodes"])
    else:
        raise ValueError(mode)
    save(mode, d)
