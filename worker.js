let session, api, last=0
onmessage=async ({data:m})=>{
  const {id,sid,v}=m
  if(v!==1 || id<=last || (session && sid!==session)) return
  session=sid
  last=id
  const reply=(result,error)=>postMessage({v,id,sid,result,error},result instanceof ArrayBuffer?[result]:[])
  try {
    if(m.module){
      api=engine(m.module)
      return reply(true)
    }
    if(m.file){
      const head=new Uint8Array(await m.file.slice(0,100).arrayBuffer())
      const rc=api.header(head,m.file.size)
      if(rc!==1) return reply(null,rc)
      api.open(new Uint8Array(await m.file.arrayBuffer()))
      return reply(api.query({action:3}))
    }
    reply(api.query(m.request))
  } catch { reply(null,-4) }
}
