import React, { useEffect } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

export default function IncidentMap({ location, services = [], staging = [] }) {
  useEffect(() => {
    if (!location) return

    const map = L.map('incident-map').setView([location.lat, location.lng], 13)

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: '&copy; OpenStreetMap contributors',
    }).addTo(map)

    const incidentMarker = L.marker([location.lat, location.lng]).addTo(map)
    incidentMarker.bindPopup('Incident location')

    services.forEach((s) => {
      if (s.location && s.location.lat && s.location.lng) {
        const m = L.marker([s.location.lat, s.location.lng]).addTo(map)
        m.bindPopup(`${s.name} — ${s.type}`)
      }
    })

    staging.forEach((st, i) => {
      // staging can be strings or GeoPoints; try to parse
      if (st && st.lat && st.lng) {
        const m = L.circle([st.lat, st.lng], { radius: 200 }).addTo(map)
        m.bindPopup(`Staging ${i + 1}`)
      }
    })

    return () => {
      map.off()
      map.remove()
    }
  }, [location, services, staging])

  return (
    <div id="incident-map" style={{ height: 300, width: '100%' }} aria-label="Incident map" />
  )
}
