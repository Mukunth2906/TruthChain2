import { useEffect, useState } from 'react'
import axios from 'axios'

export default function Nodes() {
  const [peers, setPeers] = useState([])
  const [resolveResult, setResolveResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [err, setErr] = useState('')

  const load = async () => {
    try {
      const r = await axios.get('/api/peers')
      setPeers(r.data)
    } catch (e) {
      setErr(e.message)
    }
  }

  useEffect(() => {
    load()
    const t = setInterval(load, 7000)
    return () => clearInterval(t)
  }, [])

  const resolve = async () => {
    setLoading(true)
    setResolveResult(null)
    try {
      const r = await axios.post('/api/resolve')
      setResolveResult(r.data)
      load()
    } catch (e) {
      setErr(e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <h2 className="text-2xl font-bold">Nodes</h2>
        <button onClick={resolve} disabled={loading} className="btn btn-primary">
          {loading ? 'Resolving…' : 'Resolve Consensus'}
        </button>
      </div>
      {err && <div className="text-red-400">{err}</div>}
      <div className="grid md:grid-cols-3 gap-4">
        {peers.map((p) => (
          <div key={p.url} className="panel">
            <div className="flex items-center justify-between">
              <div className="font-bold">Node :{p.port}</div>
              <span className={`pill border ${p.status === 'online' ? 'border-emerald-500/40 text-emerald-300 bg-emerald-500/10' : 'border-red-500/40 text-red-300 bg-red-500/10'}`}>
                {p.status}
              </span>
            </div>
            <div className="text-xs text-slate-400 mt-1">{p.url}{p.self ? ' (this node)' : ''}</div>
            <div className="mt-3 text-sm">Chain length: <b>{p.chain_length}</b></div>
            <div className="mt-1 text-xs text-slate-500 break-all font-mono">
              tip: {p.last_block_hash ? `${p.last_block_hash.slice(0, 16)}…` : '—'}
            </div>
          </div>
        ))}
      </div>

      {resolveResult && (
        <div className="panel">
          <h3 className="font-bold text-lg mb-2">Consensus Result</h3>
          <div className={resolveResult.replaced ? 'text-yellow-400' : 'text-emerald-400'}>
            {resolveResult.replaced ? '⚠️ Chain replaced' : '✓ No change — local chain is authoritative'}
          </div>
          <div className="text-sm text-slate-400 mt-1">Reason: {resolveResult.reason}</div>
          <div className="text-xs text-slate-500 mt-1">
            Length: {resolveResult.length} | Peers responded: {resolveResult.responding_peers} |
            Duration: {resolveResult.duration_ms?.toFixed?.(2)} ms
          </div>
        </div>
      )}
    </div>
  )
}
