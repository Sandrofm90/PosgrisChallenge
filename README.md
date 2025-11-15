# Route Planner — FastAPI + PostGIS + React

This edition delivers everything in the challenge **plus**:
- ✅ PostGIS geodesic math (GEOGRAPHY) for totals and per-leg stats
- ✅ Road-network distances via external providers (**OSRM / ORS / Google**) with **DB caching**
- ✅ GPX **simplification before upload** (slider) — client-side RDP + optional server-side
- ✅ Map-drawing UX: **click to add waypoints**, **drag markers**, **drag to reorder**
- ✅ Nearby & BBox search, GeoJSON export (with simplify), GPX export
- ✅ Alembic migrations + a seed script
- ✅ Docker Compose: PostGIS DB + backend runs **alembic upgrade** at start + frontend
- ✅ Postman collection & environment included (from your upload) so reviewers can test quickly. fileciteturn0file2 fileciteturn0file1

---

## Quick start (Docker)

```bash
docker compose up --build
```

- API: http://localhost:8000 (Swagger at `/docs`)
- Web: http://localhost:5173

### Choosing a road provider

Set these env vars (in a `.env` or your shell) before `docker compose up`:

```bash
# one of: NONE | OSRM | ORS | GOOGLE
export DISTANCE_PROVIDER=OSRM

# OSRM (public demo or your own server)
export OSRM_BASE_URL=https://router.project-osrm.org

# ORS
export ORS_API_KEY=your_ors_key

# Google Directions
export GOOGLE_MAPS_API_KEY=your_google_key
export GOOGLE_REGION=us  # optional hint
```

The backend caches responses in `route_cost_cache` for `ROUTE_CACHE_TTL_SECONDS` (default: 86400 sec).

---

## API (highlights)
- `POST /api/routes` — create route (stores geodesic total; **also stores road totals if provider enabled**)
- `GET /api/routes` — list routes (search/sort/pagination; includes `road_distance_m` / `road_duration_s` if available)
- `GET /api/routes/{id}` — details (waypoints, legs, totals, provider+status, GeoJSON line)
- `GET /api/routes/nearby?lat=&lng=&radius=` — within radius (meters) using `ST_DWithin`
- `GET /api/routes/within?minLat=&minLng=&maxLat=&maxLng=` — intersect bbox
- `POST /api/metrics/preview` — geodesic total + **optional road preview** (provider + cache)
- `GET /api/routes/{id}/geojson?simplify_m=5` — GeoJSON with optional simplification (meters)
- `GET /api/routes/{id}/export.gpx` — GPX download
- `POST /api/routes/import/gpx?simplify_m=10` — upload GPX; server can simplify before persisting

---

## Frontend UX upgrades
- **Create Route**: live geodesic preview; if provider is enabled, also shows road distance/time. Click the map to add points, drag markers to refine, and drag rows to reorder.
- **Import GPX**: upload `.gpx`, use a slider (0–100 m) to simplify **before upload**, preview on map, and create the route from the simplified points.

---

## Database & Migrations

- `routes.geom` → `GEOGRAPHY(LineString, 4326)`; `waypoints.geom` → `GEOGRAPHY(Point, 4326)`
- Extensions: `postgis`, `pg_trgm`
- Cache table: `route_cost_cache` for provider results
- **Alembic**:
  - Config at `backend/alembic.ini`
  - Migrations at `backend/migrations/versions/`
  - Backend container runs `alembic upgrade head` on start (`backend/start.sh`)

### Seed

- SQL seed runs automatically via Compose (`database/seed.sql`).
- Programmatic seed also available: `python -m app.seeds.seed` (see `backend/seeds/seed.py`).

---

## Local dev (no Docker)

```bash
createdb routeplanner
psql -d routeplanner -c "CREATE EXTENSION IF NOT EXISTS postgis;"
psql -d routeplanner -c "CREATE EXTENSION IF NOT EXISTS pg_trgm;"
psql -d routeplanner -f database/schema.sql
psql -d routeplanner -f database/seed.sql

cd backend
cp .env.example .env
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload

cd frontend
cp .env.example .env
npm install
npm run dev
```

---

## Notes
- Provider calls are **best-effort**: if a provider is down or quota-limited, route creation still works; `provider_status` explains what happened.
- Cache entries are keyed by a SHA-256 of ordered coordinates plus provider+profile; TTL is configurable.
- Client-side RDP is approximate (equirectangular); for DB-side simplification, use the GeoJSON export with `simplify_m` or the server-side GPX import parameter.

---
