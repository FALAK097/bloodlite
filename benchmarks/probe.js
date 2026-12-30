// Loaded only by the benchmark controller, before navigation. Do not bundle.
;(() => {
  const now = () => performance.now()
  const stats = (window.probe = {
    replies: [],
    tasks: [],
    instances: [],
    compiles: [],
  })
  new PerformanceObserver((batch) => {
    for (const t of batch.getEntries())
      stats.tasks.push([t.startTime, t.duration])
  }).observe({ type: 'longtask', buffered: true })
  for (const key of ['compile', 'instantiate']) {
    const fn = WebAssembly[key]
    WebAssembly[key] = async (...args) => {
      const t = now()
      const value = await fn(...args)
      stats[key === 'compile' ? 'compiles' : 'instances'].push(now() - t)
      return value
    }
  }
  function observeWorker() {
    const now = () => performance.now()
    let phases = {},
      memory
    const begin = now()
    WebAssembly.Instance = new Proxy(WebAssembly.Instance, {
      construct(target, args) {
        const t = now(),
          instance = new target(...args)
        phases.instance = now() - t
        memory = instance.exports.memory
        return instance
      },
    })
    const api = engine
    engine = (...args) => {
      const obj = api(...args)
      for (const key of ['header', 'query', 'open', 'openFile']) {
        const fn = obj[key]
        if (!fn) continue
        if (key === 'openFile') {
          obj[key] = async (...params) => {
            const t = now()
            try {
              return await fn(...params)
            } finally {
              phases.open = now() - t
            }
          }
          continue
        }
        obj[key] = (...params) => {
          const part =
            key !== 'query'
              ? key
              : params[0].format
                ? 'export'
                : params[0].action === 3
                  ? 'catalog'
                  : params[0].op === 10
                    ? 'foreign'
                    : params[0].op === 11
                      ? 'columns'
                      : 'page'
          const t = now()
          try {
            return fn(...params)
          } finally {
            phases[part] = now() - t
          }
        }
      }
      return obj
    }
    const read = Blob.prototype.arrayBuffer
    Blob.prototype.arrayBuffer = async function () {
      const t = now(),
        data = await read.call(this)
      phases[data.byteLength === 100 ? 'headRead' : 'fullRead'] = now() - t
      phases.readBytes = (phases.readBytes || 0) + data.byteLength
      return data
    }
    const send = postMessage.bind(self)
    self.postMessage = (payload, transfer) => {
      payload.stats = {
        ...phases,
        linear: memory?.buffer.byteLength,
        workerAge: now() - begin,
        posted: performance.timeOrigin + now(),
      }
      phases = {}
      send(payload, transfer)
    }
  }
  const NativeBlob = Blob
  window.Blob = class extends NativeBlob {
    constructor(parts, opts) {
      if (opts?.type === 'text/javascript')
        parts = [...parts, '\n;(' + observeWorker.toString() + ')();']
      super(parts, opts)
    }
  }
  window.Worker = class extends Worker {
    constructor(...args) {
      const start = now()
      super(...args)
      this.addEventListener('message', (e) => {
        const received = now(),
          d = e.data
        if (!d.stats) return
        const r = {
          ...d.stats,
          transfer: performance.timeOrigin + received - d.stats.posted,
          received,
          age: received - start,
        }
        stats.replies.push(r)
        setTimeout(() => {
          r.afterTask = now() - received
        }, 0)
      })
    }
  }
  const replace = Element.prototype.replaceChildren
  Element.prototype.replaceChildren = function (...args) {
    if (this.id === 'grid' && args[0]?.tagName === 'TABLE') {
      const r = stats.replies.at(-1)
      if (r) r.buildDom = now() - r.received
    }
    return replace.apply(this, args)
  }
})()
