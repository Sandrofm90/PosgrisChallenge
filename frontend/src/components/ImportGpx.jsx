import React, { useState } from 'react'
import { createRoute } from '../api'
import Map from './map/Map'

function parseGpx(xmlText) {
  const doc = new DOMParser().parseFromString(xmlText, 'application/xml')
  const pts = Array.from(doc.querySelectorAll('trkpt')).map(el => ({
    latitude: parseFloat(el.getAttribute('lat')),
    longitude: parseFloat(el.getAttribute('lon'))
  })).filter(p => !Number.isNaN(p.latitude) && !Number.isNaN(p.longitude))
  return pts
}

function simplifyRdpMeters(points, epsilon) {
  if (points.length <= 2 || epsilon <= 0) return points
  const lat0 = points.reduce((s,p) => s+p.latitude, 0)/points.length
  const latToM = 111320.0, lngToM = 111320.0 * Math.cos(lat0 * Math.PI/180)
  const toXY = (p) => [p.latitude*latToM, p.longitude*lngToM]
  function perp(p, a, b) {
    const [ax, ay] = toXY(a), [bx, by] = toXY(b), [px, py] = toXY(p)
    const dx=bx-ax, dy=by-ay
    if (!dx && !dy) return Math.hypot(px-ax, py-ay)
    const t = Math.max(0, Math.min(1, ((px-ax)*dx + (py-ay)*dy)/(dx*dx+dy*dy)))
    const cx=ax+t*dx, cy=ay+t*dy
    return Math.hypot(px-cx, py-cy)
  }
  function rdp(arr) {
    if (arr.length <= 2) return arr
    const a = arr[0], b = arr[arr.length-1]
    let maxD = -1, idx = -1
    for (let i=1;i<arr.length-1;i++) {
      const d = perp(arr[i], a, b)
      if (d > maxD) { maxD = d; idx = i }
    }
    if (maxD > epsilon) {
      const left = rdp(arr.slice(0, idx+1)), right = rdp(arr.slice(idx))
      return left.slice(0,-1).concat(right)
    } else {
      return [a, b]
    }
  }
  return rdp(points)
}

export default function ImportGpx() {
  const [file, setFile] = useState(null)
  const [name, setName] = useState('')
  const [points, setPoints] = useState([])
  const [epsilon, setEpsilon] = useState(10)
  const [simp, setSimp] = useState([])
  const [busy, setBusy] = useState(false)

  const onFile = async (e) => {
    const f = e.target.files?.[0]
    if (!f) return
    setFile(f); setName(f.name.replace(/\.gpx$/i,''))
    const xml = await f.text()
    const pts = parseGpx(xml)
    setPoints(pts.map((p,i)=>({ ...p, order: i+1 })))
    setSimp(pts.map((p,i)=>({ ...p, order: i+1 })))
  }
  const onSimplify = (v) => {
    const eps = parseFloat(v)
    setEpsilon(eps)
    if (!points.length) return
    const sp = simplifyRdpMeters(points, eps).map((p,i)=>({ ...p, order: i+1 }))
    setSimp(sp)
  }
  const onCreate = async () => {
    if (!simp.length || !name.trim()) return
    setBusy(true)
    try {
      const payload = { name, waypoints: simp }
      const created = await createRoute(payload)
      window.location.href = `/routes/${created.id}`
    } catch(e) { alert(e.message || 'Failed to create route') } finally { setBusy(false) }
  }

  return (
    <div className="panel">
      <h2>Import GPX</h2>
      <div className="form">
        <label> GPX file <input type="file" accept=".gpx,application/gpx+xml" onChange={onFile} /></label>
        <label> Route name <input value={name} onChange={e=>setName(e.target.value)} placeholder="Route name" /></label>
        <label> Simplify tolerance (meters)
          <input type="range" min="0" max="100" step="1" value={epsilon} onChange={e=>onSimplify(e.target.value)} />
          <small> {epsilon} m</small>
        </label>
        <div className="preview">
          <small>Original points:</small> <strong>{points.length}</strong> · <small>Simplified:</small> <strong>{simp.length}</strong>
        </div>
        <button className="btn" onClick={onCreate} disabled={!simp.length || !name.trim() || busy}>{busy ? 'Creating…' : 'Create route'}</button>
      </div>
      <div className="map-wrapper">
        <Map waypoints={simp} />
      </div>
    </div>
  )
}
