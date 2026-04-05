import {
  LineChart, Line, BarChart, Bar,
  CartesianGrid, XAxis, YAxis, Tooltip,
  ResponsiveContainer, ReferenceLine,
} from 'recharts'

export function BlockTimeChart({ data }) {
  const avg =
    data.length > 0
      ? data.reduce((a, b) => a + b.duration_ms, 0) / data.length
      : 0
  return (
    <ResponsiveContainer width="100%" height={280}>
      <LineChart data={data}>
        <CartesianGrid strokeDasharray="3 3" stroke="#1f2a44" />
        <XAxis dataKey="block_index" stroke="#94a3b8" />
        <YAxis stroke="#94a3b8" />
        <Tooltip contentStyle={{ background: '#121828', border: '1px solid #1f2a44' }} />
        <ReferenceLine y={avg} stroke="#5eead4" strokeDasharray="4 4" label={{ value: `avg ${avg.toFixed(0)}ms`, fill: '#5eead4', position: 'insideTopRight' }} />
        <Line type="monotone" dataKey="duration_ms" stroke="#5eead4" strokeWidth={2} dot={{ r: 3 }} />
      </LineChart>
    </ResponsiveContainer>
  )
}

export function ThroughputChart({ data }) {
  return (
    <ResponsiveContainer width="100%" height={280}>
      <BarChart data={data}>
        <CartesianGrid strokeDasharray="3 3" stroke="#1f2a44" />
        <XAxis dataKey="minute" stroke="#94a3b8" />
        <YAxis stroke="#94a3b8" allowDecimals={false} />
        <Tooltip contentStyle={{ background: '#121828', border: '1px solid #1f2a44' }} />
        <Bar dataKey="blocks" fill="#5eead4" />
      </BarChart>
    </ResponsiveContainer>
  )
}
