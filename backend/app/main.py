import os, json, io, hashlib, asyncio
from typing import List, Optional, Any, Dict, Tuple
from datetime import datetime, timedelta

from fastapi import FastAPI, HTTPException, Query, UploadFile, File, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection
from sqlalchemy import text, bindparam
from sqlalchemy.dialects import postgresql
from sqlalchemy import Float, Integer

import gpxpy, gpxpy.gpx

# Providers
from .providers import osrm as prov_osrm
from .providers import ors as prov_ors
from .providers import google as prov_google

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg://routeplanner:routeplanner@localhost:5432/routeplanner")
API_TITLE = "Route Planner API (PostGIS Ultimate)"
API_VERSION = "1.2.0"
PROVIDER = "postgis"

DISTANCE_PROVIDER = os.getenv("DISTANCE_PROVIDER", "NONE").upper()
OSRM_BASE_URL = os.getenv("OSRM_BASE_URL", "https://router.project-osrm.org")
ORS_API_KEY = os.getenv("ORS_API_KEY", "")
GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY", "")
GOOGLE_REGION = os.getenv("GOOGLE_REGION", "")
CACHE_TTL_SECONDS = int(os.getenv("ROUTE_CACHE_TTL_SECONDS", "86400"))

engine = create_engine(DATABASE_URL, pool_pre_ping=True, future=True)
app = FastAPI(title=API_TITLE, version=API_VERSION)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("CORS_ALLOW_ORIGINS", "*")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ------------- Schemas -------------
class WaypointIn(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    order: int = Field(..., ge=1)

class RouteCreateIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    waypoints: List[WaypointIn]
    @field_validator('waypoints')
    @classmethod
    def validate_waypoints_len(cls, v):
        if not v or len(v) < 2:
            raise ValueError("At least two waypoints are required.")
        orders = [w.order for w in v]
        if len(set(orders)) != len(orders):
            raise ValueError("Waypoint 'order' values must be unique.")
        return v

class RouteSummaryOut(BaseModel):
    id: int
    name: str
    waypoint_count: int
    total_distance_m: float
    created_at: str
    road_distance_m: Optional[float] = None
    road_duration_s: Optional[float] = None
    distance_to_point_m: Optional[float] = None

class WaypointOut(BaseModel):
    id: int
    order: int
    latitude: float
    longitude: float

class LegOut(BaseModel):
    from_order: int
    to_order: int
    distance_m: float

class RouteDetailOut(BaseModel):
    id: int
    name: str
    created_at: str
    total_distance_m: float
    road_distance_m: Optional[float] = None
    road_duration_s: Optional[float] = None
    provider: Optional[str] = None
    provider_status: Optional[str] = None
    waypoints: List[WaypointOut]
    legs: List[LegOut]
    line_geojson: Optional[Dict[str, Any]] = None

class MetricsPreviewIn(BaseModel):
    waypoints: List[WaypointIn]
    @field_validator('waypoints')
    @classmethod
    def validate_waypoints_len(cls, v):
        if not v or len(v) < 2:
            raise ValueError("At least two waypoints are required.")
        return v

class MetricsPreviewOut(BaseModel):
    geodesic_total_m: float
    provider: Optional[str] = None
    provider_status: Optional[str] = None
    road_total_m: Optional[float] = None
    road_total_s: Optional[float] = None
    road_leg_m: Optional[List[float]] = None
    road_leg_s: Optional[List[float]] = None

# ------------- DB helpers -------------
def get_conn() -> Connection:
    try:
        return engine.connect()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"DB connection failed: {e}")

# Hash for caching
def coords_hash(points: List[Tuple[float,float]]) -> str:
    # points as (lat,lng)
    s = "|".join([f"{p[0]:.6f},{p[1]:.6f}" for p in points])
    return hashlib.sha256(s.encode()).hexdigest()

async def get_road_metrics(points: List[Tuple[float,float]]) -> Dict[str, Any]:
    provider = DISTANCE_PROVIDER
    if provider == "NONE":
        return {"provider": None, "status":"disabled"}

    h = coords_hash(points)
    threshold = datetime.utcnow() - timedelta(seconds=CACHE_TTL_SECONDS)
    with engine.begin() as conn:
        row = conn.execute(text("""
            SELECT total_distance_m, total_duration_s, leg_distances_m, leg_durations_s, raw, provider
            FROM route_cost_cache
            WHERE provider = :provider AND profile = 'driving' AND coords_hash = :h AND created_at >= :th
        """), {"provider":provider, "h": h, "th": threshold}).mappings().first()
    if row:
        return {
            "provider": provider,
            "status": "cache_hit",
            "total_distance_m": float(row["total_distance_m"]) if row["total_distance_m"] is not None else None,
            "total_duration_s": float(row["total_duration_s"]) if row["total_duration_s"] is not None else None,
            "leg_distances_m": row["leg_distances_m"],
            "leg_durations_s": row["leg_durations_s"],
            "raw": row.get("raw")
        }

    # Fetch from provider
    if provider == "OSRM":
        # Set base URL for OSRM adapter
        prov_osrm.httpx = __import__('httpx')
        async with __import__('httpx').AsyncClient(base_url=OSRM_BASE_URL, timeout=20) as client:
            # monkey-patch inside adapter
            # We'll replicate logic here instead to ensure base URL
            coords = ";".join([f"{lng},{lat}" for (lat, lng) in points])
            url = f"/route/v1/driving/{coords}"
            params = {"overview":"false","geometries":"geojson","annotations":"distance,duration","steps":"false"}
            try:
                r = await client.get(url, params=params)
            except Exception as e:
                res = {"provider":"OSRM","status":f"error:{e}"}
            else:
                if r.status_code != 200:
                    res = {"provider":"OSRM","status":f"http_{r.status_code}"}
                else:
                    data = r.json()
                    if not data.get("routes"): res = {"provider":"OSRM","status":"no_routes"}
                    else:
                        rt = data["routes"][0]
                        legs = rt.get("legs", [])
                        leg_dists = [float(l.get("distance",0)) for l in legs]
                        leg_durs = [float(l.get("duration",0)) for l in legs]
                        res = {"provider":"OSRM","status":"ok",
                               "total_distance_m": float(rt.get("distance", sum(leg_dists))),
                               "total_duration_s": float(rt.get("duration", sum(leg_durs))),
                               "leg_distances_m": leg_dists, "leg_durations_s": leg_durs, "raw": data}
    elif provider == "ORS":
        res = await prov_ors.route(points, ORS_API_KEY)
    elif provider == "GOOGLE":
        res = await prov_google.route(points, GOOGLE_MAPS_API_KEY, GOOGLE_REGION or None)
    else:
        res = {"provider": provider, "status":"unknown_provider"}

    # Save to cache if we have values
    if res.get("provider") and res.get("status") in ("ok","cache_hit"):
        with engine.begin() as conn:
            conn.execute(text("""
                INSERT INTO route_cost_cache(provider, profile, coords_hash, total_distance_m, total_duration_s, leg_distances_m, leg_durations_s, raw)
                VALUES (:p, 'driving', :h, :td, :ts, :ld, :ls, :raw)
                ON CONFLICT (provider, profile, coords_hash)
                DO UPDATE SET total_distance_m = EXCLUDED.total_distance_m,
                              total_duration_s = EXCLUDED.total_duration_s,
                              leg_distances_m = EXCLUDED.leg_distances_m,
                              leg_durations_s = EXCLUDED.leg_durations_s,
                              raw = EXCLUDED.raw,
                              created_at = NOW()
            """), {
                "p": res["provider"],
                "h": h,
                "td": res.get("total_distance_m"),
                "ts": res.get("total_duration_s"),
                "ld": json.dumps(res.get("leg_distances_m")) if res.get("leg_distances_m") is not None else None,
                "ls": json.dumps(res.get("leg_durations_s")) if res.get("leg_durations_s") is not None else None,
                "raw": json.dumps(res.get("raw")) if res.get("raw") is not None else None
            })
    return res

# ------------- API -------------
@app.get("/")
def health():
    try:
        with engine.connect() as conn:
            version = conn.execute(text("SELECT PostGIS_Version()")).scalar_one_or_none() or "unknown"
    except Exception:
        version = "unknown"
    return {"status":"ok","provider":PROVIDER,"postgis_version":version,"road_provider":DISTANCE_PROVIDER}

@app.post("/api/routes", response_model=Dict[str, Any])
async def create_route(payload: RouteCreateIn):
    name = payload.name.strip()
    wps = sorted(payload.waypoints, key=lambda w: w.order)
    points = [(w.latitude, w.longitude) for w in wps]
    road = await get_road_metrics(points) if len(points) >= 2 else None

    with engine.begin() as conn:
        rid = conn.execute(text("INSERT INTO routes(name, provider, provider_status, road_distance_m, road_duration_s) VALUES (:n, :prov, :pstat, :rd, :rs) RETURNING id"), {
            "n": name,
            "prov": road.get("provider") if road else None,
            "pstat": road.get("status") if road else None,
            "rd": road.get("total_distance_m") if road and road.get("status") in ("ok","cache_hit") else None,
            "rs": road.get("total_duration_s") if road and road.get("status") in ("ok","cache_hit") else None,
        }).scalar_one()
        for i, (lat,lng) in enumerate(points, start=1):
            conn.execute(text("""
                INSERT INTO waypoints(route_id, latitude, longitude, order_index, geom)
                VALUES (:rid, :lat, :lng, :ord, ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography)
            """), {"rid": rid, "lat": lat, "lng": lng, "ord": i})
        conn.execute(text("""
            WITH ordered AS (
              SELECT w.geom::geometry AS g FROM waypoints w WHERE w.route_id = :rid ORDER BY w.order_index
            )
            UPDATE routes SET
              geom = (SELECT ST_MakeLine(g)::geography FROM ordered),
              total_distance_m = (SELECT ST_Length(ST_MakeLine(g)::geography) FROM ordered)
            WHERE id = :rid
        """), {"rid": rid})
        row = conn.execute(text("""
            SELECT r.id, r.name, r.created_at, r.total_distance_m, r.road_distance_m, r.road_duration_s,
                   (SELECT COUNT(*) FROM waypoints w WHERE w.route_id = r.id) AS waypoint_count
            FROM routes r WHERE r.id = :rid
        """), {"rid": rid}).mappings().one()
    return {
        "id": row["id"], "name": row["name"],
        "created_at": row["created_at"].isoformat(),
        "total_distance_m": float(row["total_distance_m"] or 0.0),
        "road_distance_m": float(row["road_distance_m"]) if row["road_distance_m"] is not None else None,
        "road_duration_s": float(row["road_duration_s"]) if row["road_duration_s"] is not None else None,
        "waypoint_count": int(row["waypoint_count"]),
        "provider": road.get("provider") if road else None
    }

@app.get("/api/routes", response_model=List[RouteSummaryOut])
def list_routes(
    q: Optional[str] = Query(None),
    sort: str = Query("date", pattern="^(date|distance|name|nearest)$"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    lat: Optional[float] = Query(None, ge=-90, le=90),
    lng: Optional[float] = Query(None, ge=-180, le=180)
):
    where = []
    params = {"limit": limit, "offset": offset}
    if q:
        where.append("r.name ILIKE :q"); params["q"] = f"%{q}%"
    where_sql = "WHERE " + " AND ".join(where) if where else ""
    order_sql = "ORDER BY r.created_at DESC, r.id DESC"
    if sort == "distance": order_sql = "ORDER BY r.total_distance_m DESC NULLS LAST, r.created_at DESC"
    elif sort == "name": order_sql = "ORDER BY r.name ASC, r.id DESC"
    elif sort == "nearest":
        if lat is None or lng is None: raise HTTPException(status_code=400, detail="lat & lng required for sort=nearest")
        order_sql = "ORDER BY distance_to_point_m ASC, r.created_at DESC"
    distance_select = ""
    if sort == "nearest" and lat is not None and lng is not None:
        distance_select = ", ST_Distance(r.geom, ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography) AS distance_to_point_m"
        params.update({"lat": lat, "lng": lng})
    sql = f"""
        SELECT r.id, r.name, r.created_at, r.total_distance_m, r.road_distance_m, r.road_duration_s,
               COALESCE(w.cnt,0) AS waypoint_count {distance_select}
        FROM routes r
        LEFT JOIN (SELECT route_id, COUNT(*) AS cnt FROM waypoints GROUP BY route_id) w ON w.route_id = r.id
        {where_sql} {order_sql} LIMIT :limit OFFSET :offset
    """
    with engine.connect() as conn:
        rows = conn.execute(text(sql), params).mappings().all()
    out = []
    for r in rows:
        item = {
            "id": r["id"], "name": r["name"],
            "created_at": r["created_at"].isoformat(),
            "total_distance_m": float(r["total_distance_m"] or 0.0),
            "waypoint_count": int(r["waypoint_count"] or 0),
            "road_distance_m": float(r["road_distance_m"]) if r["road_distance_m"] is not None else None,
            "road_duration_s": float(r["road_duration_s"]) if r["road_duration_s"] is not None else None
        }
        if "distance_to_point_m" in r: item["distance_to_point_m"] = float(r["distance_to_point_m"])
        out.append(item)
    return out

@app.get("/api/routes/{route_id}", response_model=RouteDetailOut)
def get_route(route_id: int):
    with engine.connect() as conn:
        route_row = conn.execute(text("""
            SELECT id, name, created_at, total_distance_m, road_distance_m, road_duration_s, provider, provider_status,
                   CASE WHEN geom IS NULL THEN NULL ELSE ST_AsGeoJSON(geom::geometry) END AS line_geojson
            FROM routes WHERE id = :id
        """), {"id": route_id}).mappings().first()
        if not route_row: raise HTTPException(status_code=404, detail="Route not found")
        wrows = conn.execute(text("""
            SELECT id, order_index, latitude, longitude FROM waypoints WHERE route_id = :rid ORDER BY order_index
        """), {"rid": route_id}).mappings().all()
        lrows = conn.execute(text("""
            WITH seq AS (
              SELECT order_index AS o1, LEAD(order_index) OVER (ORDER BY order_index) AS o2,
                     geom AS g1, LEAD(geom) OVER (ORDER BY order_index) AS g2
              FROM waypoints WHERE route_id = :rid
            )
            SELECT o1 AS from_order, o2 AS to_order,
                   CASE WHEN g2 IS NULL THEN 0 ELSE ST_Distance(g1, g2) END AS distance_m
            FROM seq WHERE o2 IS NOT NULL
        """), {"rid": route_id}).mappings().all()
    return RouteDetailOut(
        id=route_row["id"], name=route_row["name"], created_at=route_row["created_at"].isoformat(),
        total_distance_m=float(route_row["total_distance_m"] or 0.0),
        road_distance_m=float(route_row["road_distance_m"]) if route_row["road_distance_m"] is not None else None,
        road_duration_s=float(route_row["road_duration_s"]) if route_row["road_duration_s"] is not None else None,
        provider=route_row["provider"], provider_status=route_row["provider_status"],
        waypoints=[WaypointOut(id=w["id"], order=w["order_index"], latitude=float(w["latitude"]), longitude=float(w["longitude"])) for w in wrows],
        legs=[LegOut(from_order=l["from_order"], to_order=l["to_order"], distance_m=float(l["distance_m"])) for l in lrows],
        line_geojson=json.loads(route_row["line_geojson"]) if route_row["line_geojson"] else None
    )

@app.get("/api/routes/nearby", response_model=List[Dict[str, Any]])
def nearby_routes(lat: float = Query(..., ge=-90, le=90), lng: float = Query(..., ge=-180, le=180), radius: float = Query(5000, ge=1)):
    with engine.connect() as conn:
        rows = conn.execute(text("""
            SELECT r.id, r.name, r.total_distance_m, r.created_at,
                   ST_Distance(r.geom, ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography) AS distance_to_point_m
            FROM routes r
            WHERE r.geom IS NOT NULL
              AND ST_DWithin(r.geom, ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography, :radius)
            ORDER BY distance_to_point_m ASC, r.created_at DESC
        """), {"lat": lat, "lng": lng, "radius": radius}).mappings().all()
    return [{
        "id": r["id"], "name": r["name"],
        "total_distance_m": float(r["total_distance_m"] or 0.0),
        "created_at": r["created_at"].isoformat(),
        "distance_to_point_m": float(r["distance_to_point_m"])
    } for r in rows]

@app.get("/api/routes/within", response_model=List[Dict[str, Any]])
def within_bbox(minLat: float = Query(..., ge=-90, le=90), minLng: float = Query(..., ge=-180, le=180), maxLat: float = Query(..., ge=90, le=90), maxLng: float = Query(..., ge=180, le=180)):
    if minLat > maxLat or minLng > maxLng: raise HTTPException(status_code=400, detail="Invalid bbox coordinates")
    with engine.connect() as conn:
        rows = conn.execute(text("""
            SELECT r.id, r.name, r.total_distance_m, r.created_at
            FROM routes r
            WHERE r.geom IS NOT NULL
              AND ST_Intersects(r.geom, ST_MakeEnvelope(:minLng, :minLat, :maxLng, :maxLat, 4326)::geography)
            ORDER BY r.created_at DESC
        """), {"minLat": minLat, "minLng": minLng, "maxLat": maxLat, "maxLng": maxLng}).mappings().all()
    return [{"id": r["id"], "name": r["name"], "total_distance_m": float(r["total_distance_m"] or 0.0), "created_at": r["created_at"].isoformat()} for r in rows]

@app.post("/api/metrics/preview", response_model=MetricsPreviewOut)
async def metrics_preview(payload: MetricsPreviewIn):
    wps = sorted(payload.waypoints, key=lambda w: w.order)

    lats = [w.latitude for w in wps]
    lngs = [w.longitude for w in wps]
    ords = [w.order for w in wps]

    sql = text("""
        WITH input(lat, lng, ord) AS (
          SELECT lat, lng, ord
          FROM unnest(:lats, :lngs, :ords) AS t(lat, lng, ord)
        ),
        ordered AS (
          SELECT ST_SetSRID(ST_MakePoint(lng, lat), 4326)::geometry AS g
          FROM input
          ORDER BY ord
        )
        SELECT ST_Length(ST_MakeLine(g)::geography) AS total_m
        FROM ordered
    """).bindparams(
        bindparam("lats", type_=postgresql.ARRAY(Float)),
        bindparam("lngs", type_=postgresql.ARRAY(Float)),
        bindparam("ords", type_=postgresql.ARRAY(Integer)),
    )

    with engine.connect() as conn:
        total = conn.execute(sql, {"lats": lats, "lngs": lngs, "ords": ords}).scalar_one()

    # Road provider metrics (optional)
    road_res = await get_road_metrics([(w.latitude, w.longitude) for w in wps])
    return {
        "geodesic_total_m": float(total),
        "provider": road_res.get("provider"),
        "provider_status": road_res.get("status"),
        "road_total_m": road_res.get("total_distance_m"),
        "road_total_s": road_res.get("total_duration_s"),
        "road_leg_m": road_res.get("leg_distances_m"),
        "road_leg_s": road_res.get("leg_durations_s"),
    }

@app.get("/api/routes/{route_id}/geojson")
def export_geojson(route_id: int, simplify_m: Optional[float] = Query(None, ge=0), as_collection: bool = Query(True)):
    with engine.connect() as conn:
        if simplify_m and simplify_m > 0:
            geojson_line = conn.execute(text("""
                SELECT ST_AsGeoJSON(ST_Transform(ST_SimplifyPreserveTopology(ST_Transform(geom::geometry, 3857), :tol), 4326))
                FROM routes WHERE id = :rid
            """), {"rid": route_id, "tol": simplify_m}).scalar_one_or_none()
        else:
            geojson_line = conn.execute(text("SELECT ST_AsGeoJSON(geom::geometry) FROM routes WHERE id = :rid"), {"rid": route_id}).scalar_one_or_none()
        if not geojson_line: raise HTTPException(status_code=404, detail="Route not found")
        points = conn.execute(text("SELECT ST_AsGeoJSON(geom::geometry) FROM waypoints WHERE route_id = :rid ORDER BY order_index"), {"rid": route_id}).scalars().all()
    line_obj = json.loads(geojson_line)
    point_feats = [{"type":"Feature","geometry":json.loads(p),"properties":{"kind":"waypoint","order":i+1}} for i,p in enumerate(points)]
    line_feat = {"type":"Feature","geometry":line_obj,"properties":{"kind":"route"}}
    if as_collection: return {"type":"FeatureCollection","features":[line_feat]+point_feats}
    return line_feat

@app.get("/api/routes/{route_id}/export.gpx")
def export_gpx(route_id: int):
    with engine.connect() as conn:
        wrows = conn.execute(text("SELECT latitude, longitude FROM waypoints WHERE route_id = :rid ORDER BY order_index"), {"rid": route_id}).mappings().all()
        rname = conn.execute(text("SELECT name FROM routes WHERE id = :rid"), {"rid": route_id}).scalar_one_or_none()
        if not wrows or not rname: raise HTTPException(status_code=404, detail="Route not found")
    gpx = gpxpy.gpx.GPX(); gpx.name = rname
    trk = gpxpy.gpx.GPXTrack(name=rname); gpx.tracks.append(trk)
    seg = gpxpy.gpx.GPXTrackSegment(); trk.segments.append(seg)
    for w in wrows:
        seg.points.append(gpxpy.gpx.GPXTrackPoint(latitude=float(w["latitude"]), longitude=float(w["longitude"])))
    xml = gpx.to_xml()
    return Response(content=xml, media_type="application/gpx+xml", headers={"Content-Disposition": f'attachment; filename="route-{route_id}.gpx"'})

@app.post("/api/routes/import/gpx", response_model=Dict[str, Any])
async def import_gpx(file: UploadFile = File(...), name: Optional[str] = None, simplify_m: Optional[float] = Query(None, ge=0)):
    data = await file.read()
    try:
        gpx = gpxpy.parse(io.BytesIO(data))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid GPX: {e}")
    pts = []
    for trk in gpx.tracks:
        for seg in trk.segments:
            for p in seg.points:
                if p.latitude is not None and p.longitude is not None:
                    pts.append((float(p.latitude), float(p.longitude)))
    if not pts:
        raise HTTPException(status_code=400, detail="No track points found in GPX")
    if simplify_m and simplify_m > 0:
        pts = rdp_simplify_meters(pts, simplify_m)
    payload = RouteCreateIn(name=name or (gpx.name or file.filename or "Imported Route"),
                            waypoints=[WaypointIn(latitude=lat, longitude=lng, order=i+1) for i,(lat,lng) in enumerate(pts)])
    return await create_route(payload)

# --- Simple RDP simplification in meters (approximate) ---
import math
def _to_xy_m(pt, lat0):
    # naive equirectangular projection around lat0
    lat, lng = pt
    m_per_deg_lat = 111320.0
    m_per_deg_lng = 111320.0 * math.cos(math.radians(lat0))
    return (lat * m_per_deg_lat, lng * m_per_deg_lng)
def _perp_dist_m(p, a, b, lat0):
    ax, ay = _to_xy_m(a, lat0); bx, by = _to_xy_m(b, lat0); px, py = _to_xy_m(p, lat0)
    dx, dy = bx-ax, by-ay
    if dx == 0 and dy == 0:
        return math.hypot(px-ax, py-ay)
    t = max(0.0, min(1.0, ((px-ax)*dx + (py-ay)*dy)/(dx*dx+dy*dy)))
    cx, cy = ax + t*dx, ay + t*dy
    return math.hypot(px-cx, py-cy)
def rdp_simplify_meters(points: List[Tuple[float,float]], epsilon_m: float) -> List[Tuple[float,float]]:
    if len(points) <= 2: return points
    lat0 = sum(p[0] for p in points)/len(points)
    def rdp(pts):
        if len(pts) <= 2: return pts
        a, b = pts[0], pts[-1]
        max_d = -1.0; idx = -1
        for i in range(1, len(pts)-1):
            d = _perp_dist_m(pts[i], a, b, lat0)
            if d > max_d: max_d, idx = d, i
        if max_d > epsilon_m:
            left = rdp(pts[:idx+1]); right = rdp(pts[idx:])
            return left[:-1] + right
        else:
            return [a, b]
    return rdp(points)

@app.delete("/api/routes/{route_id}", status_code=204)
def delete_route(route_id: int):
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM waypoints WHERE route_id = :rid"), {"rid": route_id})
        res = conn.execute(text("DELETE FROM routes WHERE id = :rid"), {"rid": route_id})
        if res.rowcount == 0: raise HTTPException(status_code=404, detail="Route not found")
    return

@app.put("/api/routes/{route_id}", response_model=Dict[str, Any])
async def update_route(route_id: int, payload: RouteCreateIn):
    name = payload.name.strip()
    wps = sorted(payload.waypoints, key=lambda w: w.order)
    points = [(w.latitude, w.longitude) for w in wps]
    road = await get_road_metrics(points) if len(points) >= 2 else None
    with engine.begin() as conn:
        exists = conn.execute(text("SELECT 1 FROM routes WHERE id = :rid"), {"rid": route_id}).first()
        if not exists: raise HTTPException(status_code=404, detail="Route not found")
        conn.execute(text("UPDATE routes SET name=:n, provider=:prov, provider_status=:pstat, road_distance_m=:rd, road_duration_s=:rs WHERE id=:rid"), {
            "n": name, "rid": route_id,
            "prov": road.get("provider") if road else None,
            "pstat": road.get("status") if road else None,
            "rd": road.get("total_distance_m") if road and road.get("status") in ("ok","cache_hit") else None,
            "rs": road.get("total_duration_s") if road and road.get("status") in ("ok","cache_hit") else None,
        })
        conn.execute(text("DELETE FROM waypoints WHERE route_id = :rid"), {"rid": route_id})
        for i, (lat,lng) in enumerate(points, start=1):
            conn.execute(text("""
                INSERT INTO waypoints(route_id, latitude, longitude, order_index, geom)
                VALUES (:rid, :lat, :lng, :ord, ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography)
            """), {"rid": route_id, "lat": lat, "lng": lng, "ord": i})
        conn.execute(text("""
            WITH ordered AS (
              SELECT w.geom::geometry AS g FROM waypoints w WHERE w.route_id = :rid ORDER BY w.order_index
            )
            UPDATE routes SET
              geom = (SELECT ST_MakeLine(g)::geography FROM ordered),
              total_distance_m = (SELECT ST_Length(ST_MakeLine(g)::geography) FROM ordered)
            WHERE id = :rid
        """), {"rid": route_id})
        row = conn.execute(text("SELECT id,name,created_at,total_distance_m,road_distance_m,road_duration_s FROM routes WHERE id=:rid"), {"rid": route_id}).mappings().one()
    return {
        "id": row["id"], "name": row["name"],
        "created_at": row["created_at"].isoformat(),
        "total_distance_m": float(row["total_distance_m"] or 0.0),
        "road_distance_m": float(row["road_distance_m"]) if row["road_distance_m"] is not None else None,
        "road_duration_s": float(row["road_duration_s"]) if row["road_duration_s"] is not None else None,
        "provider": road.get("provider") if road else None
    }
