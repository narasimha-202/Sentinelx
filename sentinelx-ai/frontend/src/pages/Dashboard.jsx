import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts'
import { Loader2 } from 'lucide-react'
import { getDashboardStats } from '../services/api.js'
import SeverityBadge from '../components/SeverityBadge.jsx'

const SEVERITY_COLORS = { low: '#2e7d32', medium: '#f9a825', high: '#ef6c00', critical: '#c62828' }

export default function Dashboard() {
  const [stats, setStats] = useState(null)

  useEffect(() => {
    const load = () => getDashboardStats().then(setStats).catch(() => {})
    load()
    const interval = setInterval(load, 15000) // real-time-ish polling
    return () => clearInterval(interval)
  }, [])

  if (!stats) {
    return (
      <div className="flex items-center gap-2 text-slate-500">
        <Loader2 className="animate-spin" size={18} /> Loading dashboard…
      </div>
    )
  }

  const severityData = Object.entries(stats.by_severity).map(([level, count]) => ({ level, count }))
  const typeData = Object.entries(stats.by_type).map(([name, value]) => ({ name, value }))

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-sentinel-900 mb-1">Admin Dashboard</h1>
        <p className="text-slate-500">Real-time overview of all reported incidents.</p>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard label="Total Incidents" value={stats.total_incidents} />
        <StatCard label="Critical" value={stats.by_severity.critical || 0} accent="#c62828" />
        <StatCard label="High" value={stats.by_severity.high || 0} accent="#ef6c00" />
        <StatCard label="Resolved" value={stats.by_status.resolved || 0} accent="#2e7d32" />
      </div>

      <div className="grid md:grid-cols-2 gap-6">
        <ChartCard title="Incidents by Severity">
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={severityData}>
              <XAxis dataKey="level" tick={{ fontSize: 12 }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
              <Tooltip />
              <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                {severityData.map((entry, i) => (
                  <Cell key={i} fill={SEVERITY_COLORS[entry.level] || '#94a3b8'} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Incidents by Disaster Type">
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie data={typeData} dataKey="value" nameKey="name" outerRadius={80} label>
                {typeData.map((_, i) => (
                  <Cell key={i} fill={['#0e7490', '#2e7d32', '#f9a825', '#ef6c00', '#c62828', '#6d28d9'][i % 6]} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>

      <div className="bg-white rounded-2xl shadow-sm border border-slate-200">
        <h2 className="font-semibold text-sentinel-900 px-5 pt-5 pb-2">Recent Incidents</h2>
        <div className="divide-y divide-slate-100">
          {stats.recent.map((inc) => (
            <Link
              key={inc.incident_id}
              to={`/incidents/${inc.incident_id}`}
              className="flex items-center justify-between px-5 py-3 hover:bg-slate-50 transition"
            >
              <div>
                <p className="font-medium text-slate-700">{inc.incident_id}</p>
                <p className="text-xs text-slate-400">
                  {inc.disaster_type.replace('_', ' ')} · {inc.address || 'No address'}
                </p>
              </div>
              <SeverityBadge level={inc.severity_level} />
            </Link>
          ))}
          {stats.recent.length === 0 && (
            <p className="px-5 py-6 text-slate-400 text-sm">No incidents reported yet.</p>
          )}
        </div>
      </div>
    </div>
  )
}

function StatCard({ label, value, accent = '#0e7490' }) {
  return (
    <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-4">
      <p className="text-xs text-slate-400 mb-1">{label}</p>
      <p className="text-2xl font-bold" style={{ color: accent }}>{value}</p>
    </div>
  )
}

function ChartCard({ title, children }) {
  return (
    <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-5">
      <h2 className="font-semibold text-sentinel-900 mb-3">{title}</h2>
      {children}
    </div>
  )
}
