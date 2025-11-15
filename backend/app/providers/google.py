import httpx, urllib.parse

def _fmt_latlng(p): return f"{p[0]},{p[1]}"

async def route(points, api_key: str, region: str | None = None):
    if len(points) < 2:
        return {"provider":"GOOGLE","status":"not_enough_points"}
    origin = _fmt_latlng(points[0])
    destination = _fmt_latlng(points[-1])
    waypoints = points[1:-1]
    if len(waypoints) > 23:
        return {"provider":"GOOGLE","status":"too_many_waypoints"}  # Directions API limit
    wp_str = "|".join(f"via:{_fmt_latlng(p)}" for p in waypoints) if waypoints else None
    params = {"origin": origin, "destination": destination, "key": api_key, "units":"metric"}
    if wp_str: params["waypoints"] = wp_str
    if region: params["region"] = region
    url = "https://maps.googleapis.com/maps/api/directions/json?" + urllib.parse.urlencode(params)
    try:
        async with httpx.AsyncClient(timeout=25) as client:
            r = await client.get(url)
    except Exception as e:
        return {"provider":"GOOGLE","status":f"error:{e}"}
    if r.status_code != 200:
        return {"provider":"GOOGLE","status":f"http_{r.status_code}"}
    data = r.json()
    if (data.get("status") or "").upper() != "OK":
        return {"provider":"GOOGLE","status":f"api:{data.get('status')}"}
    routes = data.get("routes") or []
    if not routes:
        return {"provider":"GOOGLE","status":"no_routes"}
    legs = routes[0].get("legs") or []
    leg_dists = [float(l.get("distance",{}).get("value",0)) for l in legs]  # meters
    leg_durs = [float(l.get("duration",{}).get("value",0)) for l in legs]  # seconds
    return {
        "provider":"GOOGLE","status":"ok",
        "total_distance_m": float(sum(leg_dists)),
        "total_duration_s": float(sum(leg_durs)),
        "leg_distances_m": leg_dists,
        "leg_durations_s": leg_durs,
        "raw": data
    }
