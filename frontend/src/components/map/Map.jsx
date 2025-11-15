import React, { useMemo } from 'react'
import { MapContainer, TileLayer, Marker, Polyline, useMap, useMapEvents } from 'react-leaflet'
import 'leaflet/dist/leaflet.css'
import L from 'leaflet'

delete L.Icon.Default.prototype._getIconUrl
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png'
})

function FitBounds({ points }) {
  const map = useMap()
  React.useEffect(() => {
    if (!points || points.length === 0) return
    const latlngs = points.map(p => [p.latitude, p.longitude])
    const bounds = L.latLngBounds(latlngs)
    map.fitBounds(bounds, { padding: [30, 30] })
  }, [JSON.stringify(points)])
  return null
}

function ClickToAdd({ enabled, onAdd }) {
  useMapEvents({
    click(e) {
      if (!enabled) return
      onAdd?.(e.latlng.lat, e.latlng.lng)
    }
  })
  return null
}

export default function Map({ waypoints = [], lineGeoJSON = null, editable=false, onDrag=null, onAdd=null }) {
  const center = useMemo(() => (waypoints.length ? [waypoints[0].latitude, waypoints[0].longitude] : [40.4168, -3.7038]), [waypoints])
  const poly = useMemo(() => {
    if (lineGeoJSON && lineGeoJSON.type === 'LineString') {
      return lineGeoJSON.coordinates.map(([lng, lat]) => [lat, lng])
    }
    return waypoints.map(w => [w.latitude, w.longitude])
  }, [lineGeoJSON, waypoints])
  return (
    <MapContainer center={center} zoom={14} style={{ height: '400px', width: '100%' }}>
      <TileLayer attribution='&copy; OpenStreetMap contributors' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
      {waypoints.map((w, idx) => (
        <Marker key={idx} position={[w.latitude, w.longitude]}
          draggable={editable}
          eventHandlers={editable ? {
            dragend: (e) => {
              const p = e.target.getLatLng()
              onDrag?.(idx, p.lat, p.lng)
            }
          } : {}}
        />
      ))}
      {poly.length >= 2 && <Polyline positions={poly} />}
      <FitBounds points={waypoints} />
      <ClickToAdd enabled={editable} onAdd={onAdd} />
    </MapContainer>
  )
}
