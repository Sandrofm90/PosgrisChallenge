import httpx, json

async def route(points, api_key: str):
    if len(points) < 2:
        return {"provider":"ORS","status":"not_enough_points"}
    coords = [[lng, lat] for (lat,lng) in points]
    url = "https://api.openrouteservice.org/v2/directions/driving-car"
    headers = {"Authorization": api_key, "Content-Type":"application/json"}
    body = {"coordinates": coords, "instructions": False, "preference":"fastest"}
    try:
        async with httpx.AsyncClient(timeout=25) as client:
            r = await client.post(url, headers=headers, json=body)
    except Exception as e:
        return {"provider":"ORS","status":f"error:{e}"}
    if r.status_code != 200:
        return {"provider":"ORS","status":f"http_{r.status_code}"}
    data = r.json()
    routes = data.get("routes") or []
    if not routes:
        return {"provider":"ORS","status":"no_routes"}
    route = routes[0]
    summary = route.get("summary") or {}
    segments = route.get("segments") or []
    leg_dists = [float(s.get("distance",0)) for s in segments]
    leg_durs = [float(s.get("duration",0)) for s in segments]
    return {
        "provider":"ORS","status":"ok",
        "total_distance_m": float(summary.get("distance", sum(leg_dists))),
        "total_duration_s": float(summary.get("duration", sum(leg_durs))),
        "leg_distances_m": leg_dists,
        "leg_durations_s": leg_durs,
        "raw": data
    }
