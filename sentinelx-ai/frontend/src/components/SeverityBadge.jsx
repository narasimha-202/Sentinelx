const COLORS = {
  low: 'bg-danger-low',
  medium: 'bg-danger-medium',
  high: 'bg-danger-high',
  critical: 'bg-danger-critical',
}

export default function SeverityBadge({ level, score }) {
  const color = COLORS[level] || 'bg-slate-400'
  return (
    <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-white text-xs font-bold uppercase tracking-wide ${color}`}>
      {level} {score != null && `· ${score}/100`}
    </span>
  )
}
