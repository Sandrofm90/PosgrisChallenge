import React, { useState, useEffect, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { createRoute, previewMetrics } from '../api'
import Map from './map/Map'

const emptyWp = (order, lat=40.4168, lng=-3.7038) => ({ latitude: lat, longitude: lng, order })

export default function RouteForm() {
  const [name, setName] = useState('New Route')
  const [waypoints, setWaypoints] = useState([emptyWp(1), emptyWp(2)])
  const [preview, setPreview] = useState(null)
  const [busy, setBusy] = useState(false)
  const nav = useNavigate()

  useEffect(() => {
    const run = async () => {
      try { setPreview(await previewMetrics(waypoints)) } catch { setPreview(null) }
    }
    if (waypoints.length >= 2) run()
  }, [JSON.stringify(waypoints)])

  const addWp = () => setWaypoints(prev => [...prev, emptyWp(prev.length + 1)])
  const removeWp = (idx) => setWaypoints(prev => prev.filter((_, i) => i !== idx).map((w, i) => ({ ...w, order: i+1 })))
  const update = (idx, key, val) => setWaypoints(prev => prev.map((w, i) => i === idx ? { ...w, [key]: val } : w))
  const onMapAdd = (lat, lng) => setWaypoints(prev => [...prev, { latitude: lat, longitude: lng, order: prev.length+1 }])
  const onMarkerDrag = (idx, lat, lng) => setWaypoints(prev => prev.map((w,i)=> i===idx ? ({...w, latitude: lat, longitude: lng}) : w))
  const dragIndex = useRef(null)
  const onDragStart = (idx) => (e) => { dragIndex.current = idx; e.dataTransfer.effectAllowed = 'move' }
  const onDragOver = (idx) => (e) => { e.preventDefault(); e.dataTransfer.dropEffect = 'move' }
  const onDrop = (idx) => (e) => {
    e.preventDefault()
    const from = dragIndex.current
    if (from === null || from === idx) return
    setWaypoints(prev => {
      const arr = prev.slice()
      const [moved] = arr.splice(from, 1)
      arr.splice(idx, 0, moved)
      return arr.map((w, i) => ({ ...w, order: i+1 }))
    })
    dragIndex.current = null
  }

  const disabledReason = busy ? 'Saving…' : (waypoints.length < 2 ? 'Add at least 2 waypoints' : (!name.trim() ? 'Enter a name' : ''))

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    try {
      const created = await createRoute({ name, waypoints })
      nav(`/routes/${created.id}`)
    } catch (e) { alert(e.message || 'Failed to create route') } finally { setBusy(false) }
  }

  return (
    <div className="panel">
      <h2>Create Route</h2>
      <form onSubmit={submit} className="form">
        <label> Name
          <input value={name} onChange={e => setName(e.target.value)} placeholder="Route name" required maxLength={100}/>
        </label>
        <div className="waypoints">
          <div className="waypoints-header">
            <strong>Waypoints</strong>
            <div>
              <button type="button" onClick={addWp}>+ Add</button>
            </div>
          </div>
          {waypoints.map((w, idx) => (
            <div key={idx} className="waypoint-row" draggable
              onDragStart={onDragStart(idx)} onDragOver={onDragOver(idx)} onDrop={onDrop(idx)}>
              <span>#{idx+1}</span>
              <input type="number" step="0.000001" value={w.latitude} onChange={e => update(idx, 'latitude', parseFloat(e.target.value))} />
              <input type="number" step="0.000001" value={w.longitude} onChange={e => update(idx, 'longitude', parseFloat(e.target.value))} />
              <button type="button" onClick={() => removeWp(idx)} disabled={waypoints.length <= 2}>Remove</button>
            </div>
          ))}
        </div>
        <div className="preview">
          <div><small>Geodesic (PostGIS): </small><strong>{preview ? `${preview.geodesic_total_m.toFixed(1)} m` : '-'}</strong></div>
          {preview?.road_total_m != null && <div><small>Road (provider): </small><strong>{preview.road_total_m.toFixed(1)} m</strong> <small> · {(preview.road_total_s/60).toFixed(1)} min</small></div>}
          {preview?.provider && <div><small>Provider:</small> {preview.provider} <small>({preview.provider_status})</small></div>}
        </div>
        <button type="submit" disabled={busy || waypoints.length < 2 || !name.trim()}>{busy ? 'Saving...' : 'Save Route'}</button>
        {disabledReason && <div className="hint">{disabledReason}</div>}
      </form>
      <div className="map-wrapper">
        <Map waypoints={waypoints} editable onAdd={onMapAdd} onDrag={onMarkerDrag} />
      </div>
      <p className="hint">Tip: Click the map to add a waypoint. Drag markers to fine-tune. Drag rows to reorder.</p>
    </div>
  )
}
