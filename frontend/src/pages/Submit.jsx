import { useState } from 'react'
import axios from 'axios'

export default function Submit() {
  const [content, setContent] = useState('')
  const [author, setAuthor] = useState('')
  const [loading, setLoading] = useState(false)
  const [phase, setPhase] = useState('') // 'detect' | 'mine' | ''
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [fakeNonce, setFakeNonce] = useState(0)

  const canSubmit = content.trim().length >= 100 && author.trim().length > 0 && !loading

  const submit = async () => {
    setError('')
    setResult(null)
    setLoading(true)
    setPhase('detect')
    let nonceTimer = null
    try {
      // Fake incrementing nonce animation while request is in flight
      setTimeout(() => setPhase('mine'), 700)
      nonceTimer = setInterval(() => setFakeNonce((n) => n + Math.floor(Math.random() * 1500) + 200), 120)
      const r = await axios.post('/api/submit', { content, author })
      setResult(r.data)
    } catch (e) {
      setError(e?.response?.data?.detail || e.message)
    } finally {
      if (nonceTimer) clearInterval(nonceTimer)
      setLoading(false)
      setPhase('')
      setFakeNonce(0)
    }
  }

  const d = result?.ai_detection
  const prob = d?.ai_probability ?? 0
  const verdict = d?.verdict || ''
  const verdictColor =
    verdict === 'AI-Generated' ? 'bg-red-500/20 text-red-300 border-red-500/40'
    : verdict === 'Human-Written' ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40'
    : 'bg-yellow-500/20 text-yellow-300 border-yellow-500/40'

  // probability gauge using SVG arc
  const radius = 70
  const circ = Math.PI * radius
  const offset = circ - (prob / 100) * circ
  const gaugeColor = prob >= 70 ? '#ef4444' : prob <= 35 ? '#10b981' : '#f59e0b'

  return (
    <div className="space-y-6">
      <div className="panel">
        <h2 className="text-2xl font-bold mb-4">Submit content</h2>
        <label className="block text-sm text-slate-400 mb-1">Author name</label>
        <input
          value={author}
          onChange={(e) => setAuthor(e.target.value)}
          className="w-full bg-slate-900 border border-tcborder rounded-lg px-3 py-2 mb-4"
          placeholder="Your name or handle"
        />
        <label className="block text-sm text-slate-400 mb-1">
          Content ({content.trim().length}/100 min)
        </label>
        <textarea
          value={content}
          onChange={(e) => setContent(e.target.value)}
          rows={10}
          className="w-full bg-slate-900 border border-tcborder rounded-lg px-3 py-2 mb-4 font-mono text-sm"
          placeholder="Paste text to analyze and record on-chain (≥100 characters)…"
        />
        <button
          disabled={!canSubmit}
          onClick={submit}
          className={`btn ${canSubmit ? 'btn-primary' : 'bg-slate-700 text-slate-400 cursor-not-allowed'}`}
        >
          {loading ? (phase === 'detect' ? 'Analyzing with Gemini…' : 'Mining block…') : 'Analyze & Mine'}
        </button>
        {error && <div className="text-red-400 mt-3 text-sm">{String(error)}</div>}
      </div>

      {loading && (
        <div className="panel flex items-center gap-4">
          <div className={`w-10 h-10 rounded-md border-2 border-tcaccent ${phase === 'mine' ? 'animate-spin' : 'animate-pulse'}`} />
          <div>
            <div className="font-semibold text-tcaccent">
              {phase === 'detect' ? 'Running AI detection…' : 'Mining PoW block…'}
            </div>
            {phase === 'mine' && (
              <div className="text-xs text-slate-400 font-mono">
                nonce ≈ {fakeNonce.toLocaleString()} | difficulty = 0000
              </div>
            )}
          </div>
        </div>
      )}

      {result && (
        <div className="grid md:grid-cols-2 gap-6">
          <div className="panel">
            <h3 className="font-bold text-lg mb-3">AI Detection</h3>
            <div className="flex items-center gap-6">
              <svg width="160" height="100" viewBox="0 0 160 100">
                <path d={`M 10 90 A ${radius} ${radius} 0 0 1 150 90`} stroke="#1f2a44" strokeWidth="12" fill="none" />
                <path
                  d={`M 10 90 A ${radius} ${radius} 0 0 1 150 90`}
                  stroke={gaugeColor}
                  strokeWidth="12"
                  fill="none"
                  strokeDasharray={circ}
                  strokeDashoffset={offset}
                  strokeLinecap="round"
                />
                <text x="80" y="80" textAnchor="middle" fontSize="28" fontWeight="bold" fill={gaugeColor}>
                  {prob}%
                </text>
              </svg>
              <div>
                <span className={`pill border ${verdictColor}`}>{verdict}</span>
                <div className="mt-2 text-sm text-slate-400">Confidence: {d.confidence}</div>
              </div>
            </div>
            <div className="mt-4">
              <div className="text-xs text-slate-400 mb-1">Signals</div>
              <div className="flex flex-wrap gap-2">
                {d.signals.map((s, i) => <span key={i} className="pill">{s}</span>)}
              </div>
            </div>
            <div className="mt-4 text-sm italic text-slate-300">"{d.reasoning}"</div>
          </div>

          <div className="panel">
            <h3 className="font-bold text-lg mb-3">Block Mined ✓</h3>
            <div className="text-sm space-y-1">
              <div><span className="text-slate-400">Index:</span> #{result.block.index}</div>
              <div className="break-all"><span className="text-slate-400">Hash:</span> <span className="font-mono">{result.block.hash}</span></div>
              <div><span className="text-slate-400">Nonce:</span> {result.block.nonce.toLocaleString()}</div>
              <div><span className="text-slate-400">Mining time:</span> {result.mining_duration_ms.toFixed(2)} ms</div>
              <div><span className="text-slate-400">Network delay:</span> {result.network_delay_ms.toFixed(2)} ms</div>
              <div><span className="text-slate-400">Timestamp:</span> {new Date(result.block.timestamp * 1000).toLocaleString()}</div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
