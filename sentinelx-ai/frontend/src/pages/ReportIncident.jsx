import { useState, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { UploadCloud, MapPin, Loader2, AlertTriangle } from 'lucide-react'
import { analyzeIncidentAsync, pollIncidentStatus } from '../services/api.js'
import LanguageSelector from '../components/LanguageSelector.jsx'

export default function ReportIncident() {
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState(null)
  const [note, setNote] = useState('')
  const [address, setAddress] = useState('')
  const [coords, setCoords] = useState(null)
  const [languages, setLanguages] = useState(['en'])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const fileInput = useRef(null)
  const navigate = useNavigate()

  function handleFile(e) {
    const f = e.target.files?.[0]
    if (!f) return
    setFile(f)
    setPreview(f.type.startsWith('video/') ? null : URL.createObjectURL(f))
  }

  function useMyLocation() {
    if (!navigator.geolocation) return
    navigator.geolocation.getCurrentPosition(
      (pos) => setCoords({ lat: pos.coords.latitude, lng: pos.coords.longitude }),
      () => setError('Could not get your location — you can enter an address instead.')
    )
  }

  async function handleSubmit(e) {
    e.preventDefault()
    if (!file) {
      setError('Please select an image of the disaster scene.')
      return
    }
    setLoading(true)
    setError(null)
    try {
      const { incident_id } = await analyzeIncidentAsync({
        file,
        reporterNote: note,
        lat: coords?.lat,
        lng: coords?.lng,
        address,
        languages,
      })
      const finalStatus = await pollIncidentStatus(incident_id)
      if (finalStatus.status === 'failed') {
        setError(finalStatus.error || 'Analysis failed. Please try again.')
        setLoading(false)
        return
      }
      navigate(`/incidents/${incident_id}`)
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Analysis failed. Please try again.')
      setLoading(false)
    }
  }

  return (
    <div className="max-w-2xl mx-auto">
      <h1 className="text-2xl font-bold text-sentinel-900 mb-1">Report a Disaster</h1>
      <p className="text-slate-500 mb-6">
        Upload a photo of the scene. Our AI agents will detect the disaster type,
        assess severity, plan a rescue response, find nearby help, and generate
        a report — usually within seconds.
      </p>

      <form onSubmit={handleSubmit} className="bg-white rounded-2xl shadow-sm border border-slate-200 p-6 space-y-5">
        <div
          onClick={() => fileInput.current?.click()}
          className="border-2 border-dashed border-slate-300 rounded-xl p-8 text-center cursor-pointer hover:border-sentinel-500 transition"
        >
          {preview ? (
            <img src={preview} alt="preview" className="max-h-64 mx-auto rounded-lg object-contain" />
          ) : file ? (
            <div className="text-slate-500">
              <UploadCloud className="mx-auto mb-2" size={36} />
              <p>{file.name} (video — a keyframe will be extracted for analysis)</p>
            </div>
          ) : (
            <div className="text-slate-400">
              <UploadCloud className="mx-auto mb-2" size={36} />
              <p>Click to upload a photo or short video of the scene</p>
              <p className="text-xs mt-1">JPEG, PNG, WebP, MP4, MOV, WebM</p>
            </div>
          )}
          <input
            ref={fileInput}
            type="file"
            accept="image/*,video/mp4,video/quicktime,video/webm,video/x-matroska"
            onChange={handleFile}
            className="hidden"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">
            What's happening? (optional context)
          </label>
          <textarea
            value={note}
            onChange={(e) => setNote(e.target.value)}
            rows={3}
            placeholder="e.g. Water rising fast near the market, several families trapped on rooftops"
            className="w-full rounded-lg border border-slate-300 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-sentinel-500"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Location</label>
          <div className="flex gap-2">
            <input
              value={address}
              onChange={(e) => setAddress(e.target.value)}
              placeholder="Address or landmark"
              className="flex-1 rounded-lg border border-slate-300 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-sentinel-500"
            />
            <button
              type="button"
              onClick={useMyLocation}
              className="flex items-center gap-1 px-3 py-2 rounded-lg border border-slate-300 text-sm hover:bg-slate-50"
            >
              <MapPin size={16} /> Use my location
            </button>
          </div>
          {coords && (
            <p className="text-xs text-slate-400 mt-1">
              Location captured: {coords.lat.toFixed(4)}, {coords.lng.toFixed(4)}
            </p>
          )}
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700 mb-2">
            Guidance languages
          </label>
          <LanguageSelector selected={languages} onChange={setLanguages} />
        </div>

        {error && (
          <div className="flex items-start gap-2 text-sm text-red-600 bg-red-50 rounded-lg p-3">
            <AlertTriangle size={18} className="shrink-0 mt-0.5" />
            {error}
          </div>
        )}

        <button
          type="submit"
          disabled={loading}
          className="w-full flex items-center justify-center gap-2 bg-sentinel-500 hover:bg-sentinel-600 text-white font-semibold py-3 rounded-xl transition disabled:opacity-60"
        >
          {loading ? (
            <>
              <Loader2 className="animate-spin" size={18} /> Analyzing with AI agents — this can take up to 30s…
            </>
          ) : (
            'Analyze & Get Response Plan'
          )}
        </button>
      </form>
    </div>
  )
}
