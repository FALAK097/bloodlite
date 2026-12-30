"""Repeat an unindexed no-match search and restore the full first page."""

from common import browser, digest, F, env, save
from matrix import measure, n, stage, close

d = env()
f = F / "mib5.db"
d.update(fixture=digest(f), samples=[], errors=[])
with browser() as (_, p, url):
    p.add_init_script(path="benchmarks/ui.js")
    p.goto(url)
    p.wait_for_selector("#demo:enabled")
    p.context.set_offline(True)
    stage(p, f)
    assert p.evaluate(measure)["rows"] == 100
    p.evaluate("work('selectOrders')")
    expected = p.inner_text("#grid tbody")
    for i in range(-1, n):
        try:
            row = dict(i=i)
            for action in ["scan", "clear"]:
                row[action] = p.evaluate(
                    """async action=>{
                 const el=id=>document.getElementById(id)
                 if(action==='scan'){
                    el('filter').click()
                    el('field').value='note'
                    el('op').selectedIndex=6
                    el('value').value='no hit'
                 }
                 const t=performance.now()
                 el(action==='scan'?'apply':'clear').click()
                 const done=()=>el('activity').hidden && el('grid').querySelector(action==='scan'?'p':'tbody tr')
                 if(!done())await new Promise((ok,fail)=>{
                   const observer=new MutationObserver(()=>{if(done()){observer.disconnect();clearTimeout(timer);ok()}})
                   const timer=setTimeout(()=>{observer.disconnect();fail(Error('timeout'))},6000)
                   observer.observe(el('grid'),{subtree:true,childList:true})
                 })
                 const dom=performance.now()-t
                 await new Promise(requestAnimationFrame)
                 await new Promise(requestAnimationFrame)
                 return {dom,paint:performance.now()-t}
                }""",
                    action,
                )
            assert p.inner_text("#grid tbody") == expected
            d["samples"].append(row)
        except Exception as e:
            d["errors"].append([i, str(e)[:200]])
            raise
        finally:
            save("revisit", d)
    p.evaluate(close)
