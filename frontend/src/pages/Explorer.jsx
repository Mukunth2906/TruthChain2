import { useEffect, useState } from 'react'
import axios from 'axios'
import BlockCard from '../components/BlockCard.jsx'

export default function Explorer() {
  const [chain, setChain] = useState([])
  const [err, setErr] = useState('')

  const fetchChain = async () => {
    try {
      const r = await axios.get('/api/chain')
      setChain(r.data.chain || [])
      setErr('')
    } catch (e) {
      setErr(e.message)
    }
  }

  useEffect(() => {
    fetchChain()
    const t = setInterval(fetchChain, 10000)
    return () => clearInterval(t)
  }, [])

  const reversed = [...chain].reverse()

  return (
    <div>
      <div className="flex justify-between items-center mb-4">
        <h2 className="text-2xl font-bold">Chain Explorer</h2>
        <div className="text-sm text-slate-400">Length: {chain.length}</div>
      </div>
      {err && <div className="text-red-400 mb-3">{err}</div>}
      <div className="grid md:grid-cols-2 gap-4">
        {reversed.map((b) => <BlockCard key={b.index} block={b} />)}
      </div>
    </div>
  )
}
