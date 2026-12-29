from pathlib import Path

from common import browser, env, save

d = env()
with browser() as (_, p, url):
    p.goto(url)
    p.wait_for_selector("#open:enabled")
    js = next(Path("dist/assets").glob("*.js")).read_text()
    b64 = js.split('const binary="')[1].split('"')[0]
    d["decoded"] = p.evaluate(
        """async b64=>{
 const legacy=()=>Uint8Array.from(atob(b64),c=>c.charCodeAt(0)),native=()=>Uint8Array.fromBase64(b64)
 const result=[]
 for(let i=-1;i<30;i++){
  const row={i},values=[]
  for(const key of (i%2?['legacy','native']:['native','legacy'])){
   const t=performance.now()
   const x=key==='legacy'?legacy():native()
   row[key]=performance.now()-t
   values.push(x)
  }
  const [a,b]=values
  if(a.length!==b.length||!a.every((v,j)=>v===b[j]))throw Error('bytes differ')
  result.push(row)
 }
 return result
 }""",
        b64,
    )
save("decode", d)
