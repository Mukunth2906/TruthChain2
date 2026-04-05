export default function BlockCard({ block }) {
  const d = block.data || {}
  const prob = d.ai_probability ?? 0
  const verdict = d.verdict || 'Unknown'
  const verdictColor =
    verdict === 'AI-Generated'
      ? 'bg-red-500/20 text-red-300 border-red-500/40'
      : verdict === 'Human-Written'
      ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40'
      : 'bg-yellow-500/20 text-yellow-300 border-yellow-500/40'
  const barColor = prob >= 70 ? 'bg-red-500' : prob <= 35 ? 'bg-emerald-500' : 'bg-yellow-500'

  const shortHash = block.hash
    ? `${block.hash.slice(0, 12)}…${block.hash.slice(-6)}`
    : ''

  const ts = block.timestamp
    ? new Date(block.timestamp * 1000).toLocaleString()
    : '—'

  return (
    <div className="panel">
      <div className="flex items-center justify-between">
        <div className="font-bold text-lg">Block #{block.index}</div>
        <span className={`pill border ${verdictColor}`}>{verdict}</span>
      </div>
      <div className="mt-2 text-xs text-slate-400 font-mono break-all">{shortHash}</div>
      <div className="mt-1 text-xs text-slate-500">{ts}</div>
      <div className="mt-3 text-sm">
        <div className="text-slate-400">Author</div>
        <div className="font-medium">{d.author || '—'}</div>
      </div>
      <div className="mt-3">
        <div className="flex justify-between text-xs text-slate-400">
          <span>AI probability</span>
          <span>{prob}%</span>
        </div>
        <div className="w-full h-2 bg-slate-800 rounded-full mt-1 overflow-hidden">
          <div className={`h-2 ${barColor}`} style={{ width: `${prob}%` }} />
        </div>
      </div>
      {d.content_preview && (
        <div className="mt-3 text-sm text-slate-300 italic bg-slate-900/40 rounded p-2 border border-tcborder">
          "{d.content_preview}"
        </div>
      )}
    </div>
  )
}
