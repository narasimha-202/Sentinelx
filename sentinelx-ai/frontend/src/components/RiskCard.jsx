import React from 'react'

export default function RiskCard({ forecast }) {
  if (!forecast) return null

  const {
    horizon_hours,
    probability_increase,
    expected_severity,
    expected_people_at_risk_change,
    key_drivers,
    confidence,
  } = forecast

  return (
    <div className="border rounded-lg p-3 bg-white text-sm">
      <div className="flex items-start justify-between">
        <div>
          <p className="font-medium text-slate-700">In {horizon_hours} hour{horizon_hours !== 1 ? 's' : ''}</p>
          {key_drivers && key_drivers.length > 0 && (
            <p className="text-xs text-slate-500 mt-1">Drivers: {key_drivers.join(', ')}</p>
          )}
          {expected_people_at_risk_change && (
            <p className="text-xs text-slate-400 mt-1">People at risk: {expected_people_at_risk_change}</p>
          )}
        </div>
        <div className="text-right">
          <p className="text-sm font-semibold">{Math.round((probability_increase || 0) * 100)}% ↑</p>
          <p className="text-xs text-slate-500">Severity: {expected_severity ?? '—'}</p>
          {typeof confidence === 'number' && (
            <p className="text-xs text-slate-400">Confidence: {Math.round(confidence * 100)}%</p>
          )}
        </div>
      </div>
    </div>
  )
}
