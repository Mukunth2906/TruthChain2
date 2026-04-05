import { NavLink } from 'react-router-dom'

const links = [
  { to: '/submit', label: 'Submit' },
  { to: '/explorer', label: 'Explorer' },
  { to: '/nodes', label: 'Nodes' },
  { to: '/attack', label: 'Attack Sim' },
  { to: '/performance', label: 'Performance' },
]

export default function NavBar() {
  return (
    <nav className="bg-tcpanel border-b border-tcborder">
      <div className="max-w-6xl mx-auto px-6 py-4 flex items-center gap-6">
        <div className="text-xl font-bold text-tcaccent">TruthChain</div>
        <div className="flex gap-2 flex-wrap">
          {links.map((l) => (
            <NavLink
              key={l.to}
              to={l.to}
              className={({ isActive }) =>
                `px-3 py-1.5 rounded-lg text-sm font-medium ${
                  isActive ? 'bg-tcaccent text-slate-900' : 'text-slate-300 hover:bg-tcborder'
                }`
              }
            >
              {l.label}
            </NavLink>
          ))}
        </div>
      </div>
    </nav>
  )
}
