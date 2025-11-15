import React, { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { listRoutes, deleteRoute } from '../api'

function FancyRouteLink({ route }) {
  const navigate = useNavigate()
  const initials = useMemo(() => {
    if (!route?.name) return '?'
    const parts = route.name.trim().split(/\s+/).slice(0, 2)
    return parts.map(p => p[0]?.toUpperCase() || '').join('')
  }, [route?.name])

  const go = () => navigate(`/routes/${route.id}`)
  const onKeyDown = (e) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault()
      go()
    }
  }

  return (
    <div
      role="button"
      tabIndex={0}
      aria-label={`Open route ${route.name}`}
      title={`Open route: ${route.name}`}
      onClick={go}
      onKeyDown={onKeyDown}
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: '10px',
        padding: '10px 12px',
        borderRadius: '999px',
        border: '1px solid var(--accent)',
        boxShadow: '0 1px 2px rgba(0,0,0,0.25)',
        cursor: 'pointer',
        userSelect: 'none',
        transition: 'transform 120ms ease, box-shadow 120ms ease, background 120ms ease, border-color 120ms ease',
        background: 'transparent',
        color: 'var(--fg)'
      }}
      onMouseDown={(e) => { e.currentTarget.style.transform = 'scale(0.98)' }}
      onMouseUp={(e) => { e.currentTarget.style.transform = '' }}
      onMouseLeave={(e) => { e.currentTarget.style.transform = '' }}
      onFocus={(e) => { e.currentTarget.style.boxShadow = '0 0 0 3px var(--accent)' }}
      onBlur={(e) => { e.currentTarget.style.boxShadow = '0 1px 2px rgba(0,0,0,0.25)' }}
    >
      <div
        aria-hidden="true"
        style={{
          width: 32, height: 32,
          borderRadius: '50%',
          display: 'grid', placeItems: 'center',
          fontWeight: 700,
          background: 'var(--accent)',
          color: '#ffffff',
          fontSize: 12
        }}
      >
        {initials || '·'}
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', minWidth: 0 }}>
        <span style={{
          fontWeight: 600,
          lineHeight: 1.1,
          whiteSpace: 'nowrap',
          overflow: 'hidden',
          textOverflow: 'ellipsis',
          maxWidth: 260
        }}>
          {route.name || '(unnamed)'}
        </span>
        <span style={{ fontSize: 12, color: 'var(--muted)' }}>
          {route.waypoint_count ?? 0} waypoint{(route.waypoint_count ?? 0) === 1 ? '' : 's'}
        </span>
      </div>

      <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" style={{ marginLeft: 6, opacity: 0.85 }}>
        <path d="M8 5l7 7-7 7" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
      </svg>
    </div>
  )
}

/* ─── New pretty toolbar ─────────────────────────────────────────────────── */

function Toolbar({ q, setQ, sort, setSort, limit, setLimit, onApply, loading }) {
  const wrap = {
    display: 'flex',
    flexWrap: 'wrap',
    gap: 10,
    alignItems: 'center',
    justifyContent: 'space-between',
    padding: 10,
    marginBottom: 14,
    background: 'var(--panel, rgba(0,0,0,0.03))',
    border: '1px solid rgba(0,0,0,0.06)',
    borderRadius: 12
  }

  const left = { display: 'flex', flexWrap: 'wrap', gap: 10, alignItems: 'center' }
  const right = { display: 'flex', gap: 8, alignItems: 'center' }

  const pillBase = {
    height: 36,
    borderRadius: 999,
    border: '1px solid rgba(0,0,0,0.12)',
    background: 'var(--surface, #fff)',
    color: 'var(--fg)',
    display: 'inline-flex',
    alignItems: 'center',
    padding: '0 12px',
    boxShadow: '0 1px 1px rgba(0,0,0,0.06)',
  }

  const Search = (
    <label
      aria-label="Search routes by name"
      title="Search routes by name"
      style={{ ...pillBase, gap: 8, paddingRight: 10, paddingLeft: 10, minWidth: 260 }}
      onFocus={(e)=>e.currentTarget.style.boxShadow='0 0 0 3px rgba(0,0,0,0.08)'}
      onBlur={(e)=>e.currentTarget.style.boxShadow='0 1px 1px rgba(0,0,0,0.06)'}
    >
      <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" style={{ opacity: 0.7 }}>
        <path d="M15.5 14h-.79l-.28-.27A6.471 6.471 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5Zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14Z" fill="currentColor"/>
      </svg>
      <input
        placeholder="Search by name…"
        value={q}
        onChange={e => setQ(e.target.value)}
        onKeyDown={e => { if (e.key === 'Enter') onApply() }}
        style={{
          flex: 1,
          border: 'none',
          outline: 'none',
          background: 'transparent',
          fontSize: 14,
        }}
      />
      {q ? (
        <button
          type="button"
          aria-label="Clear search"
          onClick={() => setQ('')}
          style={{
            border: 'none',
            background: 'transparent',
            cursor: 'pointer',
            padding: 4,
            marginRight: -4,
            borderRadius: 6
          }}
          onMouseDown={e => e.preventDefault()}
        >
          <svg width="14" height="14" viewBox="0 0 24 24" aria-hidden="true" style={{ opacity: 0.7 }}>
            <path d="M18 6L6 18M6 6l12 12" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
          </svg>
        </button>
      ) : null}
    </label>
  )

const OrderLabel = (
  <span
    role="note"
    aria-label="Ordered by"
    title="Ordered by"
    style={{
      height: 36,
      display: 'inline-flex',
      alignItems: 'center',
      gap: 6,
      padding: '0 12px',
      borderRadius: 999,
      border: '1px solid rgba(0,0,0,0.12)',
      background: 'rgba(0,0,0,0.06)',
      color: 'var(--muted)',
      fontWeight: 600,
      letterSpacing: 0.2,
      userSelect: 'none'
    }}
  >
    <svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" style={{ opacity: 0.8 }}>
      <path d="M3 7h14M3 12h10M3 17h6" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
    </svg>
    <span>Ordered by</span>
  </span>
)



const Segmented = (
  <div
    role="group"
    aria-label="Sort"
    style={{
      display: 'inline-flex',
      borderRadius: 999,
      overflow: 'hidden',
      border: '1px solid rgba(0,0,0,0.14)',
      background: 'rgba(0,0,0,0.06)' // subtle track so inactive buttons stand out
    }}
  >
    {[
      { val: 'date', label: 'Newest' },
      { val: 'distance', label: 'Longest' },
      { val: 'name', label: 'Name' },
    ].map((opt, i) => {
      const active = sort === opt.val
      return (
        <button
          key={opt.val}
          type="button"
          aria-pressed={active}
          onClick={() => setSort(opt.val)}
          style={{
            padding: '0 12px',
            height: 36,
            border: 'none',
            cursor: 'pointer',
            background: active ? 'var(--accent)' : 'rgba(0,0,0,0.04)', // <<< no more pure white
            color: active ? '#fff' : 'var(--fg)',
            fontWeight: 600,
            letterSpacing: 0.1,
            ...(i > 0 ? { borderLeft: '1px solid rgba(0,0,0,0.12)' } : {}),
            transition: 'transform 60ms ease, background 120ms ease, color 120ms ease, box-shadow 120ms ease'
          }}
          onMouseEnter={e => { if (!active) e.currentTarget.style.background = 'rgba(0,0,0,0.08)' }}
          onMouseLeave={e => { if (!active) e.currentTarget.style.background = 'rgba(0,0,0,0.04)' }}
          onMouseDown={e => { e.currentTarget.style.transform = 'scale(0.98)' }}
          onMouseUp={e => { e.currentTarget.style.transform = '' }}
          onFocus={e => { e.currentTarget.style.boxShadow = active ? '0 0 0 3px rgba(0,0,0,0.0)' : '0 0 0 3px rgba(0,0,0,0.10)' }}
          onBlur={e => { e.currentTarget.style.boxShadow = '' }}
        >
          {opt.label}
        </button>
      )
    })}
  </div>
)


  const Limit = (
    <label title="Rows per page" style={{ ...pillBase, gap: 8 }}>
      <span style={{ fontSize: 12, color: 'var(--muted)' }}>Limit</span>
      <select
        aria-label="Rows per page"
        value={limit}
        onChange={e => setLimit(parseInt(e.target.value, 10))}
        style={{ border: 'none', outline: 'none', background: 'transparent', fontWeight: 600, cursor: 'pointer' }}
      >
        <option value={5}>5</option>
        <option value={10}>10</option>
        <option value={20}>20</option>
        <option value={50}>50</option>
        <option value={100}>100</option>
      </select>

    </label>
  )

  const Apply = (
    <button
      className="btn"
      onClick={onApply}
      disabled={loading}
      style={{
        height: 36,
        padding: '0 14px',
        borderRadius: 10,
        background: 'var(--accent)',
        color: '#fff',
        border: '1px solid var(--accent)',
        fontWeight: 700,
        letterSpacing: 0.2,
        cursor: loading ? 'not-allowed' : 'pointer',
        display: 'inline-flex',
        alignItems: 'center',
        gap: 8,
        boxShadow: '0 2px 10px rgba(0,0,0,0.08)'
      }}
    >
      {loading ? (
        <>
          <Spinner />
          Applying…
        </>
      ) : (
        <>
          <svg width="14" height="14" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M5 12h14M12 5l7 7-7 7" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
          </svg>
          Apply
        </>
      )}
    </button>
  )

  return (
    <div style={wrap}>
      <div style={left}>
        {Search}
        {OrderLabel}
        {Segmented}
      </div>
      <div style={right}>
        {Limit}
        {Apply}
      </div>
    </div>
  )
}

function Spinner() {
  return (
    <svg width="14" height="14" viewBox="0 0 50 50" aria-hidden="true" style={{ animation: 'spin 0.9s linear infinite' }}>
      <circle cx="25" cy="25" r="20" fill="none" stroke="currentColor" strokeWidth="6" strokeDasharray="31.4 188.4" strokeLinecap="round"/>
      <style>{`@keyframes spin{to{transform:rotate(360deg)}}`}</style>
    </svg>
  )
}

/* ─── Page ───────────────────────────────────────────────────────────────── */

export default function RouteList() {
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const [q, setQ] = useState('')
  const [sort, setSort] = useState('date')
  const [limit, setLimit] = useState(50)

  const load = async () => {
    setLoading(true)
    try { setItems(await listRoutes({ q, sort, limit })) }
    catch (e) { alert('Failed to load routes') }
    finally { setLoading(false) }
  }
  useEffect(() => { load() }, [])

  const onDelete = async (id) => {
    if (!confirm('Delete this route?')) return
    try { await deleteRoute(id); await load() } catch { alert('Delete failed') }
  }

  return (
    <div className="panel">
      <Toolbar
        q={q} setQ={setQ}
        sort={sort} setSort={setSort}
        limit={limit} setLimit={setLimit}
        onApply={load}
        loading={loading}
      />

      {loading ? <p>Loading…</p> : (
        <table className="table">
          <thead>
            <tr>
              <th>Route</th>
              <th>Waypoints</th>
              <th>Total distance</th>
              <th>Road distance</th>
              <th>Road duration</th>
              <th>Created</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {items.map(r => (
              <tr key={r.id}>
                <td><FancyRouteLink route={r} /></td>
                <td>{r.waypoint_count} </td>
                <td>{(r.total_distance_m || 0).toFixed(1)} m</td>
                <td>{r.road_distance_m != null ? `${r.road_distance_m.toFixed(1)} m` : 'Not implemented yet'}</td>
                <td>{r.road_duration_s != null ? `${(r.road_duration_s/60).toFixed(1)} min` : 'Not implemented yet'}</td>
                <td>{new Date(r.created_at).toLocaleString()}</td>
                <td><button className="btn" onClick={() => onDelete(r.id)}>Delete</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  )
}
