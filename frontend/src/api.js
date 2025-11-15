const BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

export async function listRoutes({ q='', sort='date', limit=50, offset=0, lat=null, lng=null } = {}) {
  const params = new URLSearchParams({ sort, limit: String(limit), offset: String(offset) })
  if (q) params.set('q', q)
  if (lat != null && lng != null) { params.set('lat', String(lat)); params.set('lng', String(lng)) }
  const res = await fetch(`${BASE}/api/routes?${params.toString()}`)
  if (!res.ok) throw new Error('Failed to list routes')
  return res.json()
}

export async function createRoute(payload) {
  const res = await fetch(`${BASE}/api/routes`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) })
  if (!res.ok) throw new Error('Failed to create route')
  return res.json()
}
export async function getRoute(id) {
  const res = await fetch(`${BASE}/api/routes/${id}`)
  if (!res.ok) throw new Error('Route not found')
  return res.json()
}
export async function previewMetrics(waypoints) {
  const res = await fetch(`${BASE}/api/metrics/preview`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ waypoints }) })
  if (!res.ok) throw new Error('Failed to preview metrics')
  return res.json()
}
export async function nearby(lat, lng, radius=5000) {
  const params = new URLSearchParams({ lat, lng, radius })
  const res = await fetch(`${BASE}/api/routes/nearby?${params.toString()}`)
  if (!res.ok) throw new Error('Failed to search nearby routes')
  return res.json()
}
export async function deleteRoute(id) {
  const res = await fetch(`${BASE}/api/routes/${id}`, { method: 'DELETE' })
  if (!res.ok) throw new Error('Failed to delete route')
  return true
}
export function gpxExportUrl(id) {
  return `${BASE}/api/routes/${id}/export.gpx`
}
export async function importGpx(file, name, simplify_m=0) {
  const fd = new FormData()
  fd.append('file', file)
  if (name) fd.append('name', name)
  const url = new URL(`${BASE}/api/routes/import/gpx`)
  if (simplify_m && simplify_m > 0) url.searchParams.set('simplify_m', String(simplify_m))
  const res = await fetch(url, { method: 'POST', body: fd })
  if (!res.ok) throw new Error('Failed to import GPX')
  return res.json()
}
