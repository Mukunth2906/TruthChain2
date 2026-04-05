import { Routes, Route, Navigate } from 'react-router-dom'
import NavBar from './components/NavBar.jsx'
import Submit from './pages/Submit.jsx'
import Explorer from './pages/Explorer.jsx'
import Nodes from './pages/Nodes.jsx'
import AttackSim from './pages/AttackSim.jsx'
import Performance from './pages/Performance.jsx'

export default function App() {
  return (
    <div className="min-h-screen">
      <NavBar />
      <main className="max-w-6xl mx-auto p-6">
        <Routes>
          <Route path="/" element={<Navigate to="/submit" replace />} />
          <Route path="/submit" element={<Submit />} />
          <Route path="/explorer" element={<Explorer />} />
          <Route path="/nodes" element={<Nodes />} />
          <Route path="/attack" element={<AttackSim />} />
          <Route path="/performance" element={<Performance />} />
        </Routes>
      </main>
    </div>
  )
}
