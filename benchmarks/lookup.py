"""Disjoint primary-key reads through the SQL tab, including UI presentation."""

import random
import sqlite3
from common import F, browser, digest, env, save
from matrix import stage, measure, close, n
from analyze import summary

f = F / "rows1000000.db"
d = env()
d.update(fixture=digest(f), samples=[], errors=[], seed=140297)
db = sqlite3.connect("file:" + str(f) + "?mode=ro", uri=True)
assert db.execute("select count(*) from records").fetchone()[0] == 1000000
with browser() as (_, p, url):
    p.goto(url)
    p.wait_for_selector("#open:enabled")
    p.context.set_offline(True)
    stage(p, f)
    assert p.evaluate(measure)["outcome"] == "rows"
    p.click("#sql")
    for i, key in enumerate(
        random.Random(d["seed"]).sample(range(1, 1000001), n + 1), -1
    ):
        sql = f"SELECT id, value FROM records WHERE id = {key}"
        expected = list(map(str, db.execute(sql).fetchone()))
        p.fill("#query", sql)
        try:
            sample = p.evaluate("""async()=>{
              const start=performance.now()
              document.getElementById('run').click()
              const frame=()=>new Promise(requestAnimationFrame)
              while(!document.querySelector('#grid tbody tr:only-child')){
                if(performance.now()-start>6000)throw Error('no result')
                await frame()
              }
              const dom=performance.now()-start
              await frame();await frame()
              const paint=performance.now()-start
              return {paint,dom,values:[...document.querySelectorAll('#grid td')].slice(1).map(td=>td.textContent)}
            }""")
            assert sample["values"] == expected
            d["samples"].append(dict(i=i, key=key, **sample))
        except Exception as e:
            d["errors"].append([i, key, str(e)[:250]])
            raise
        finally:
            save("lookup", d)
    p.evaluate(close)
db.close()
d["source_unchanged"] = d["fixture"] == digest(f)
d["statistics"] = {
    k: summary([r[k] for r in d["samples"] if r["i"] >= 0]) for k in ("paint", "dom")
}
save("lookup", d)
print(d["statistics"]["paint"])
