import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { FileDown, MapPin, Users, Building2, Languages, Loader2 } from 'lucide-react'
import { getIncident, reportPdfUrl } from '../services/api.js'
import SeverityBadge from '../components/SeverityBadge.jsx'

export default function IncidentDetail() {
  const { id } = useParams()
  const [report, setReport] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    getIncident(id).then(setReport).catch(() => setError('Could not load this incident.'))
  }, [id])

  if (error) return <p className="text-red-600">{error}</p>
  if (!report) {
    return (
      <div className="flex items-center gap-2 text-slate-500">
        <Loader2 className="animate-spin" size={18} /> Loading incident…
      </div>
    )
  }

  const { detection, severity, rescue_plan, nearby_services, guidance, address, location } = report
  const explain = report.explainability || null

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold text-sentinel-900">{report.incident_id}</h1>
          <p className="text-slate-500 text-sm">
            {detection.disaster_type.replace('_', ' ').toUpperCase()} ·{' '}
            {address || (location && `${location.lat.toFixed(3)}, ${location.lng.toFixed(3)}`) || 'Location unknown'}
          </p>
        </div>
        <SeverityBadge level={severity.level} score={severity.score} />
      </div>

      <a
        href={reportPdfUrl(report.incident_id)}
        target="_blank"
        rel="noreferrer"
        className="inline-flex items-center gap-2 text-sentinel-600 font-medium hover:underline"
      >
        <FileDown size={18} /> Download full PDF report
      </a>

      <Section title="Disaster Detection">
        <p className="text-slate-700">{detection.description}</p>
        {detection.visible_hazards?.length > 0 && (
          <div className="flex flex-wrap gap-2 mt-2">
            {detection.visible_hazards.map((h, i) => (
              <span key={i} className="text-xs bg-slate-100 text-slate-600 px-2 py-1 rounded-full">
                {h}
              </span>
            ))}
          </div>
        )}
        <p className="text-xs text-slate-400 mt-2">
          Confidence: {Math.round((detection.confidence || 0) * 100)}%
        </p>
      </Section>

      {/* NEW: Explainability Card */}
      <Section title="Explainability & Evidence">
        {explain ? (
          <>
            {explain.reasoning && (
              <div className="mb-4">
                <p className="text-sm font-medium text-slate-700 mb-1">Reasoning</p>
                <p className="text-slate-700 text-sm whitespace-pre-line">{explain.reasoning}</p>
              </div>
            )}

            {explain.confidence_breakdown && Object.keys(explain.confidence_breakdown).length > 0 && (
              <div className="mb-4">
                <p className="text-sm font-medium text-slate-700 mb-2">Confidence breakdown</p>
                <div className="space-y-2">
                  {Object.entries(explain.confidence_breakdown).map(([k, v]) => (
                    <div key={k} className="flex items-center gap-3 text-sm">
                      <div className="w-28 text-xs text-slate-500">{k.replace('_', ' ').toUpperCase()}</div>
                      <div className="flex-1 bg-slate-100 rounded-full h-3 overflow-hidden">
                        <div className="bg-sentinel-500 h-3" style={{ width: `${Math.round(v * 100)}%` }} />
                      </div>
                      <div className="w-12 text-right text-xs text-slate-500">{Math.round(v * 100)}%</div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {explain.detected_visual_features?.length > 0 && (
              <div className="mb-4">
                <p className="text-sm font-medium text-slate-700 mb-2">Detected visual features</p>
                <div className="space-y-2">
                  {explain.detected_visual_features.map((f, i) => (
                    <div key={i} className="border rounded-lg p-3 bg-white text-sm">
                      <p className="font-medium text-slate-700">{f.name}</p>
                      {f.description && <p className="text-slate-500 text-xs mt-1">{f.description}</p>}
                      {typeof f.confidence === 'number' && (
                        <div className="text-xs text-slate-500 mt-1">{Math.round(f.confidence * 100)}%</div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Optionally still show raw evidence if present in detection.evidence */}
            {detection.evidence?.length > 0 && (
              <div className="mb-4">
                <p className="text-sm font-medium text-slate-700 mb-2">Evidence items</p>
                <div className="space-y-2">
                  {detection.evidence.map((e, i) => (
                    <div key={i} className="border rounded-lg p-3 bg-white text-sm">
                      <div className="flex items-start justify-between">
                        <div>
                          <p className="font-medium text-slate-700">{e.label || (e.snippet ? e.snippet.slice(0, 60) : 'Evidence')}</p>
                          {e.snippet && <p className="text-slate-500 text-xs mt-1">{e.snippet}</p>}
                          {e.source && <p className="text-xs text-slate-400 mt-1">Source: {e.source}</p>}
                        </div>
                        {typeof e.score === 'number' && (
                          <div className="text-xs text-slate-500">{Math.round(e.score * 100)}%</div>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </>
        ) : (
          <>
            {/* existing confidence_breakdown, alternative probabilities, reasoning, evidence, detected_objects */}
            {detection.confidence_breakdown && Object.keys(detection.confidence_breakdown).length > 0 && (
              <div className="mb-4">
                <p className="text-sm font-medium text-slate-700 mb-2">Confidence breakdown</p>
                <div className="space-y-2">
                  {Object.entries(detection.confidence_breakdown).map(([k, v]) => (
                    <div key={k} className="flex items-center gap-3 text-sm">
                      <div className="w-28 text-xs text-slate-500">{k.replace('_', ' ').toUpperCase()}</div>
                      <div className="flex-1 bg-slate-100 rounded-full h-3 overflow-hidden">
                        <div className="bg-sentinel-500 h-3" style={{ width: `${Math.round(v * 100)}%` }} />
                      </div>
                      <div className="w-12 text-right text-xs text-slate-500">{Math.round(v * 100)}%</div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {detection.alternative_disaster_probabilities?.length > 0 && (
              <div className="mb-4">
                <p className="text-sm font-medium text-slate-700 mb-2">Alternative probabilities</p>
                <div className="flex flex-wrap gap-2">
                  {detection.alternative_disaster_probabilities.map((a, i) => (
                    <span key={i} className="text-xs bg-slate-50 border border-slate-100 px-2 py-1 rounded">
                      {a.disaster_type.replace('_', ' ').toUpperCase()}: {Math.round(a.probability * 100)}%
                    </span>
                  ))}
                </div>
              </div>
            )}

            {detection.reasoning && (
              <div className="mb-4">
                <p className="text-sm font-medium text-slate-700 mb-1">Reasoning</p>
                <p className="text-slate-700 text-sm whitespace-pre-line">{detection.reasoning}</p>
              </div>
            )}

            {detection.evidence?.length > 0 && (
              <div className="mb-4">
                <p className="text-sm font-medium text-slate-700 mb-2">Evidence items</p>
                <div className="space-y-2">
                  {detection.evidence.map((e, i) => (
                    <div key={i} className="border rounded-lg p-3 bg-white text-sm">
                      <div className="flex items-start justify-between">
                        <div>
                          <p className="font-medium text-slate-700">{e.label || (e.snippet ? e.snippet.slice(0, 60) : 'Evidence')}</p>
                          {e.snippet && <p className="text-slate-500 text-xs mt-1">{e.snippet}</p>}
                          {e.source && <p className="text-xs text-slate-400 mt-1">Source: {e.source}</p>}
                        </div>
                        {typeof e.score === 'number' && (
                          <div className="text-xs text-slate-500">{Math.round(e.score * 100)}%</div>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {detection.detected_objects?.length > 0 && (
              <div>
                <p className="text-sm font-medium text-slate-700 mb-2">Detected objects</p>
                <div className="grid grid-cols-2 gap-3">
                  {detection.detected_objects.map((o, i) => (
                    <div key={i} className="border rounded-lg p-3 bg-white text-sm flex items-center justify-between">
                      <div>
                        <p className="font-medium text-slate-700">{o.label}</p>
                        <p className="text-xs text-slate-400">Confidence: {Math.round((o.confidence || 0) * 100)}%</p>
                        {o.bbox && <p className="text-xs text-slate-400">BBox: {o.bbox.x},{o.bbox.y},{o.bbox.w},{o.bbox.h}</p>}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </>
        )}
      </Section>

      <Section title="Severity Assessment">
        <p className="text-slate-700">{severity.reasoning}</p>
        <div className="grid grid-cols-2 gap-4 mt-3 text-sm">
          <div className="flex items-start gap-2">
            <Users size={16} className="text-sentinel-500 mt-0.5" />
            <div>
              <p className="font-medium text-slate-700">People at risk</p>
              <p className="text-slate-500">{severity.estimated_people_at_risk || 'Unknown'}</p>
            </div>
          </div>
          <div className="flex items-start gap-2">
            <Building2 size={16} className="text-sentinel-500 mt-0.5" />
            <div>
              <p className="font-medium text-slate-700">Infrastructure damage</p>
              <p className="text-slate-500">{severity.infrastructure_damage || 'None visible'}</p>
            </div>
          </div>
        </div>
      </Section>

      <Section title="Rescue Plan">
        {rescue_plan.evacuation_recommended && (
          <div className="bg-amber-50 border border-amber-200 text-amber-800 rounded-lg p-3 mb-3 text-sm">
            ⚠ Evacuation recommended. {rescue_plan.evacuation_notes}
          </div>
        )}
        <ol className="space-y-2">
          {rescue_plan.actions
            ?.sort((a, b) => a.priority - b.priority)
            .map((a, i) => (
              <li key={i} className="flex gap-3 text-sm">
                <span className="shrink-0 w-6 h-6 rounded-full bg-sentinel-500 text-white flex items-center justify-center text-xs font-bold">
                  {a.priority}
                </span>
                <div>
                  <p className="text-slate-700">{a.action}</p>
                  <p className="text-xs text-slate-400">{a.responsible_party} · {a.timeframe}</p>
                </div>
              </li>
            ))}
        </ol>
        {rescue_plan.resources_needed?.length > 0 && (
          <p className="text-sm text-slate-500 mt-3">
            <span className="font-medium text-slate-700">Resources needed: </span>
            {rescue_plan.resources_needed.join(', ')}
          </p>
        )}
      </Section>

      <Section title="Nearby Emergency Services">
        {nearby_services?.length > 0 ? (
          <div className="space-y-2">
            {nearby_services.map((s, i) => (
              <div key={i} className="flex items-center justify-between text-sm border-b border-slate-100 pb-2">
                <div className="flex items-center gap-2">
                  <MapPin size={14} className="text-slate-400" />
                  <div>
                    <p className="text-slate-700 font-medium">{s.name}</p>
                    <p className="text-slate-400 text-xs">{s.type} · {s.address}</p>
                  </div>
                </div>
                {s.distance_km != null && (
                  <span className="text-xs text-slate-400 shrink-0">{s.distance_km} km</span>
                )}
              </div>
            ))}
          </div>
        ) : (
          <p className="text-slate-400 text-sm">No location provided — services not looked up.</p>
        )}
      </Section>

      <Section title="Multilingual Guidance" icon={Languages}>
        <div className="space-y-3">
          {guidance?.map((g, i) => (
            <div key={i}>
              <p className="text-xs font-semibold text-sentinel-600 uppercase mb-1">{g.language_name}</p>
              <p className="text-slate-700 text-sm whitespace-pre-line">{g.instructions}</p>
            </div>
          ))}
        </div>
      </Section>
    </div>
  )
}

function Section({ title, children }) {
  return (
    <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-5">
      <h2 className="font-semibold text-sentinel-900 mb-3">{title}</h2>
      {children}
    </div>
  )
}
