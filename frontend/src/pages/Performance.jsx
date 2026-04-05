import { useEffect, useState } from 'react'
import axios from 'axios'
import { BlockTimeChart, ThroughputChart } from '../components/MetricsChart.jsx'

export default function Performance() {
  const [m, setM] = useState(null)

  const load = async () => {
    try {
      const r = await axios.get('/api/metrics')
      setM(r.data)
    } catch (e) {
      // ignore
    }
  }

  useEffect(() => {
    load()
    const t = setInterval(load, 15000)
    return () => clearInterval(t)
  }, [])

  if (!m) return <div className="text-slate-400">Loading metrics…</div>

  const s = m.summary || {}
  const scal = m.scalability || {}
  const nodeCounts = Object.keys(scal).sort()

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold">Performance Analytics</h2>

      <div className="grid md:grid-cols-4 gap-4">
        <div className="stat">
          <div className="label">Avg Block Time</div>
          <div className="value">{(s.avg_block_time_ms || 0).toFixed(1)} ms</div>
        </div>
        <div className="stat">
          <div className="label">Total Blocks Mined</div>
          <div className="value">{s.total_blocks_mined || 0}</div>
        </div>
        <div className="stat">
          <div className="label">Avg Network Delay</div>
          <div className="value">{(s.avg_network_delay_ms || 0).toFixed(1)} ms</div>
        </div>
        <div className="stat">
          <div className="label">Throughput / min</div>
          <div className="value">{s.current_throughput_per_min || 0}</div>
        </div>
      </div>

      <div className="panel">
        <h3 className="font-bold mb-3">Block Creation Time</h3>
        <BlockTimeChart data={m.block_creation_time || []} />
      </div>

      <div className="panel">
        <h3 className="font-bold mb-3">Throughput (blocks per minute)</h3>
        <ThroughputChart data={m.throughput || []} />
      </div>

      <div className="panel">
        <h3 className="font-bold mb-3">Scalability (consensus resolution time)</h3>
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-slate-400 border-b border-tcborder">
              <th className="py-2">Responding peers</th>
              <th>Avg resolution time (ms)</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {nodeCounts.length === 0 && (
              <tr><td colSpan={3} className="py-4 text-slate-500">
                No consensus runs yet — trigger /resolve on the Nodes page.
              </td></tr>
            )}
            {nodeCounts.map((k) => {
              const val = scal[k]
              const status = val < 50 ? 'fast' : val < 200 ? 'normal' : 'slow'
              return (
                <tr key={k} className="border-b border-tcborder/50">
                  <td className="py-2">{k}</td>
                  <td>{val.toFixed(2)}</td>
                  <td>{status}</td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}
