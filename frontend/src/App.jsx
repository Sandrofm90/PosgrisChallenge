import React from 'react'
import { Link, useLocation } from 'react-router-dom'
export default function App({ children }) {
  const loc = useLocation()
  return (
    <div className="container">
      <header>
        <h1>Route Planner <sup>Ultimate</sup></h1>
        <nav>
          <Link to="/">Routes</Link>
          <Link to="/create" className={loc.pathname === '/create' ? 'active' : ''}>Create</Link>
          <Link to="/import" className={loc.pathname === '/import' ? 'active' : ''}>Import GPX</Link>
          <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">© OSM</a>
        </nav>
      </header>
      <main>{children}</main>
      <footer><small>API: {import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'} · Provider: PostGIS</small></footer>
    </div>
  )
}
