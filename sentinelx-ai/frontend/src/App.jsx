import { Routes, Route, Link, useLocation } from 'react-router-dom'
import { ShieldAlert, LayoutDashboard, UploadCloud } from 'lucide-react'
import ReportIncident from './pages/ReportIncident.jsx'
import IncidentDetail from './pages/IncidentDetail.jsx'
import Dashboard from './pages/Dashboard.jsx'

function NavLink({ to, icon: Icon, children }) {
  const location = useLocation()
  const active = location.pathname === to
  return (
    <Link
      to={to}
      className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition ${
        active ? 'bg-sentinel-500 text-white' : 'text-slate-600 hover:bg-slate-100'
      }`}
    >
      <Icon size={18} />
      {children}
    </Link>
  )
}

export default function App() {
  return (
    <div className="min-h-screen flex flex-col">
      <header className="bg-white border-b border-slate-200 sticky top-0 z-10">
        <div className="max-w-6xl mx-auto px-4 py-3 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <ShieldAlert className="text-sentinel-500" size={26} />
            <span className="font-bold text-lg text-sentinel-900">SentinelX AI</span>
          </div>
          <nav className="flex gap-2">
            <NavLink to="/" icon={UploadCloud}>Report Incident</NavLink>
            <NavLink to="/dashboard" icon={LayoutDashboard}>Admin Dashboard</NavLink>
          </nav>
        </div>
      </header>

      <main className="flex-1 max-w-6xl w-full mx-auto px-4 py-8">
        <Routes>
          <Route path="/" element={<ReportIncident />} />
          <Route path="/incidents/:id" element={<IncidentDetail />} />
          <Route path="/dashboard" element={<Dashboard />} />
        </Routes>
      </main>

      <footer className="text-center text-xs text-slate-400 py-4">
        SentinelX AI — Autonomous Disaster Intelligence Platform
      </footer>
    </div>
  )
}
