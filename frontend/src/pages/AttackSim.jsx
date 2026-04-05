import { useState } from 'react'
import axios from 'axios'

function lineColor(evt) {
  const e = (evt.event || '').toLowerCase()
  if (e.includes('51_percent_attack') || e.includes('force_push') || e.includes('mined_tampered')) return 'text-red-400'
  if (e.includes('invalid') || e.includes('reject')) return 'text-yellow-400'
  if (e.includes('defense') || e.includes('accepted')) return 'text-emerald-400'
  return 'text-slate-300'
}

export default function AttackSim() {
  const [logs, setLogs] = useState([])
  const [busy, setBusy] = useState(false)

  const push = (items) => setLogs((prev) => [...prev, ...items])

  const run51 = async () => {
    setBusy(true)
    push([{ timestamp: new Date().toISOString(), event: 'ui', detail: '▶ running 51% attack…' }])
    try {
      const r = await axios.post('/api/simulate/attack')
      push(r.data.logs || [])
    } catch (e) {
      push([{ timestamp: new Date().toISOString(), event: 'error', detail: e.message }])
    } finally {
      setBusy(false)
    }
  }

  const runInvalid = async () => {
    setBusy(true)
    push([{ timestamp: new Date().toISOString(), event: 'ui', detail: '▶ injecting invalid blocks…' }])
    try {
      const r = await axios.post('/api/simulate/invalid_block')
      push(r.data.logs || [])
    } catch (e) {
      push([{ timestamp: new Date().toISOString(), event: 'error', detail: e.message }])
    } finally {
      setBusy(false)
    }
  }

  const clear = () => setLogs([])

  return (
    <div className="space-y-5">
      <div className="flex gap-3 flex-wrap">
        <button className="btn btn-primary" disabled={busy} onClick={run51}>Simulate 51% Attack</button>
        <button className="btn btn-primary" disabled={busy} onClick={runInvalid}>Inject Invalid Block</button>
        <button className="btn btn-ghost" onClick={clear}>Clear Log</button>
      </div>

      <div className="panel p-0 overflow-hidden">
        <div className="px-4 py-2 border-b border-tcborder text-xs uppercase tracking-wider text-slate-400">
          Live Attack Log
        </div>
        <div className="bg-black/60 h-[460px] overflow-y-auto p-3 font-mono text-xs">
          {logs.length === 0 && <div className="text-slate-600">— empty —</div>}
          {logs.map((l, i) => (
            <div key={i} className={lineColor(l)}>
              <span className="text-slate-600">[{l.timestamp}]</span>{' '}
              <span className="font-bold">{l.event}</span>{' '}
              <span className="text-slate-400">
                {typeof l.detail === 'string' ? l.detail : JSON.stringify(l.detail)}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
