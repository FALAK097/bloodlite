"""Compare real sort cancellation against a synthetic unresponsive worker."""

from common import F, browser, digest, env, save
from matrix import close, measure, n, preload, stage

d = env()
d.update(samples=[], errors=[], fixture=digest(F / "mib5.db"))
with browser() as (_, p, url):
    p.goto(url)
    p.wait_for_selector("#demo:enabled")
    p.context.set_offline(True)
    stage(p, F / "mib5.db")
    for i in range(-1, n):
        for method in ["sort", "busy"] if i % 2 else ["busy", "sort"]:
            row = dict(i=i, method=method)
            try:
                p.evaluate(preload)
                assert p.evaluate(measure)["rows"] == 100
                w = p.workers[-1]
                if method == "busy":
                    w.evaluate(
                        """()=>{setTimeout(()=>{const end=performance.now()+5000;while(performance.now()<end){}},0)}"""
                    )
                p.evaluate(
                    """()=>document.querySelector('#objects button:nth-child(5)').click()"""
                )
                if method == "sort":
                    p.wait_for_selector("tbody tr")
                    p.evaluate(
                        """()=>document.querySelector('thead th:nth-child(6) button').click()"""
                    )
                row["input"] = (
                    p.evaluate("""async()=>{const t=performance.now(),s=document.querySelector('#search')
      const pending=!document.querySelector('#activity').hidden
      s.value='ord';s.dispatchEvent(new Event('input'))
      const filtered=document.querySelector('#objects button').hidden
      if(document.querySelector('#activity').hidden||!filtered)return null
      await new Promise(requestAnimationFrame);await new Promise(requestAnimationFrame)
      return {pending,paint:performance.now()-t,stillBusy:!document.querySelector('#activity').hidden}
    }""")
                )
                if method == "sort":
                    # Dispatch a new sort if the input-to-paint test outlasted the previous one.
                    p.wait_for_selector("#activity[hidden]", state="attached")
                with w.expect_event("close", timeout=7000):
                    cancel = p.evaluate(
                        """async sort=>{
       if(sort){
         document.querySelector('thead th:nth-child(6) button').click()
       }
       if(document.querySelector('#activity').hidden)return null
       const t=performance.now()
       document.querySelector('#cancel').click()
       return {start:performance.timeOrigin+t,dispatch:performance.now()-t}
     }""",
                        method == "sort",
                    )
                    if not cancel:
                        p.evaluate(close)
                        raise RuntimeError("operation finished before cancel")
                row["dispatch"] = cancel["dispatch"]
                row["close"] = (
                    p.evaluate("performance.timeOrigin+performance.now()")
                    - cancel["start"]
                )
                p.evaluate(close)
                p.evaluate(preload)
                row["recover"] = p.evaluate(measure)["paint"]
                p.evaluate(close)
                p.wait_for_timeout(30)
            except Exception as e:
                row["error"] = str(e)[:200]
                d["errors"].append(row["error"])
                p.evaluate(close)
            d["samples"].append(row)
            save("cancel", d)
