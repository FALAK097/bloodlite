"""Measure wide-grid churn and frame delivery during deterministic two-axis scroll."""

from common import browser, env, F, digest, save
from matrix import stage, measure, n
from analyze import summary

file = F / "wide100.db"
d = env()
d.update(fixture=digest(file), samples=[], errors=[], viewport=[1120, 720])
with browser() as (_, p, url):
    p.set_viewport_size(dict(width=1120, height=720))
    p.goto(url)
    p.wait_for_selector("#open:enabled")
    p.context.set_offline(True)
    stage(p, file)
    d["open"] = p.evaluate(measure)
    for i in range(-1, n):
        try:
            sample = p.evaluate(
                """async reverse=>{
             const pane=document.querySelector('#grid'), frame=()=>new Promise(requestAnimationFrame)
             const x=pane.scrollWidth-pane.clientWidth,y=pane.scrollHeight-pane.clientHeight
             if(x<1000||y<1000)throw Error('missing overflow')
             let created=0, intervals=[]
             const watcher=new MutationObserver(batch=>{
               for(const m of batch)for(const node of m.addedNodes)if(node.nodeName==='TR')created+=node.cells.length
             })
             watcher.observe(pane,{childList:true,subtree:true})
             let prev=await frame()
             for(let j=1;j<=24;j++){
               const fraction=reverse?1-j/24:j/24
               pane.scrollTo(x*fraction,y*fraction)
               const t=await frame()
               intervals.push(t-prev);prev=t
             }
             await frame()
             watcher.disconnect()
             const tr=pane.querySelector('tr[data-index="'+(reverse?0:99)+'"]')
             if(!tr||tr.lastElementChild.textContent!==(reverse?'0':'99'))throw Error('missing endpoint')
             return {intervals,created,mounted:pane.querySelectorAll('td').length,ms:intervals.reduce((a,b)=>a+b)}
            }""",
                (i + 1) % 2 == 1,
            )
            d["samples"].append(dict(i=i, **sample))
        except Exception as err:
            d["errors"].append([i, str(err)[:300]])
            raise
        finally:
            save("grid", d)
rows = d["samples"][1:]
d["stats"] = {k: summary([r[k] for r in rows]) for k in ("created", "mounted", "ms")}
d["stats"]["interval"] = summary([t for r in rows for t in r["intervals"]])
print(d["stats"])
save("grid", d)
