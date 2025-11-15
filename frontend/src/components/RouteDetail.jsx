import React, { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { getRoute, gpxExportUrl } from '../api'
import Map from './map/Map'

function BackLink() {
  return (
    <Link to="/" className="btn back-link" aria-label="Back to list">
      <svg
        aria-hidden="true"
        width="18"
        height="18"
        viewBox="0 0 24 24"
        className="icon"
      >
        <path d="M15.5 19l-7-7 7-7" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
      </svg>
      <span>Back to routes</span>
    </Link>
  )
}

export default function RouteDetail() {
  const { id } = useParams()
  const [route, setRoute] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    (async () => {
      setLoading(true)
      try {
        setRoute(await getRoute(id))
      } catch {
        alert('Failed to load route')
      } finally {
        setLoading(false)
      }
    })()
  }, [id])

  if (loading) return <p>Loading…</p>
  if (!route) return <p>Not found</p>

  return (
    <div className="panel">
      <div className="heading-row">
        <h2>{route.name}</h2>
        <div className="actions">
          <BackLink />
          <a className="btn" href={gpxExportUrl(id)} download>Export GPX</a>
        </div>
      </div>

      <p>
        <strong>Total distance:</strong> {route.total_distance_m.toFixed(1)} m
        {route.road_distance_m != null && (
          <>
            <br/>
            <strong>Road (provider):</strong> {route.road_distance_m.toFixed(1)} m · {(route.road_duration_s/60).toFixed(1)} min
          </>
        )}
        {route.provider && (
          <> <br/><small>Provider:</small> {route.provider} <small>({route.provider_status})</small></>
        )}
      </p>

      <div className="grid">
        <div>
          <h3>Waypoints</h3>
          <ol>{route.waypoints.map(w => (
            <li key={w.id}>{w.latitude.toFixed(6)}, {w.longitude.toFixed(6)} (#{w.order})</li>
          ))}</ol>

          <h3>Legs</h3>
          <ol>{route.legs.map((l,i) => (
            <li key={i}>#{l.from_order} → #{l.to_order}: {l.distance_m.toFixed(1)} m</li>
          ))}</ol>
        </div>

        <div className="map-wrapper">
          <Map waypoints={route.waypoints} lineGeoJSON={route.line_geojson} />
        </div>
      </div>
    </div>
  )
}
