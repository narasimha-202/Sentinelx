import axios from 'axios'

export const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

const client = axios.create({ baseURL: API_BASE, timeout: 60000 })

function buildForm({ file, reporterNote, lat, lng, address, languages }) {
  const form = new FormData()
  form.append('file', file)
  form.append('reporter_note', reporterNote || '')
  if (lat != null) form.append('lat', lat)
  if (lng != null) form.append('lng', lng)
  if (address) form.append('address', address)
  form.append('languages', (languages || ['en']).join(','))
  return form
}

/** Synchronous analyze — waits for the full pipeline (10-30s). */
export async function analyzeIncident(params) {
  const { data } = await client.post('/api/incidents/analyze', buildForm(params), {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

/** Kicks off analysis in the background and returns immediately with a job id. */
export async function analyzeIncidentAsync(params) {
  const { data } = await client.post('/api/incidents/analyze-async', buildForm(params), {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data // { incident_id, status }
}

export async function getIncidentStatus(id) {
  const { data } = await client.get(`/api/incidents/${id}/status`)
  return data // { incident_id, status, error }
}

/** Polls /status until analyzed/failed, then returns the status result.
 *  Call getIncident() separately once status === 'analyzed'. */
export async function pollIncidentStatus(id, { intervalMs = 2000, timeoutMs = 120000 } = {}) {
  const start = Date.now()
  while (Date.now() - start < timeoutMs) {
    const status = await getIncidentStatus(id)
    if (status.status === 'analyzed' || status.status === 'failed') return status
    await new Promise((r) => setTimeout(r, intervalMs))
  }
  throw new Error('Analysis timed out — please try again.')
}

export async function getIncident(id) {
  const { data } = await client.get(`/api/incidents/${id}`)
  return data
}

export async function listIncidents(limit = 50) {
  const { data } = await client.get(`/api/incidents`, { params: { limit } })
  return data
}

export async function getDashboardStats() {
  const { data } = await client.get('/api/dashboard/stats')
  return data
}

export function reportPdfUrl(incidentId) {
  return `${API_BASE}/api/incidents/${incidentId}/report.pdf`
}
