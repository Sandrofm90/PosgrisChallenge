import httpx, math

async def route(points):
    # points: [(lat, lng), ...]
    if len(points) < 2:
        return {"provider":"OSRM","status":"not_enough_points"}
    coords = ";".join([f"{lng},{lat}" for (lat,lng) in points])
    url = f"/route/v1/driving/{coords}"
    params = {"overview":"false","geometries":"geojson","annotations":"distance,duration","steps":"false"}
    async with httpx.AsyncClient(base_url="", timeout=20) as client:
        try:
            # Allow full base URL to be provided in client; we will set base beforehand
            r = await client.get(url, params=params)
        except Exception as e:
            return {"provider":"OSRM","status":f"error:{e}"}
    if r.status_code != 200:
        return {"provider":"OSRM","status":f"http_{r.status_code}"}
    data = r.json()
    if not data.get("routes"):
        return {"provider":"OSRM","status":"no_routes"}
    route = data["routes"][0]
    # OSRM returns meters/seconds
    legs = route.get("legs", [])
    leg_dists = [float(l.get("distance",0)) for l in legs]
    leg_durs = [float(l.get("duration",0)) for l in legs]
    return {
        "provider":"OSRM","status":"ok",
        "total_distance_m": float(route.get("distance", sum(leg_dists))),
        "total_duration_s": float(route.get("duration", sum(leg_durs))),
        "leg_distances_m": leg_dists,
        "leg_durations_s": leg_durs,
        "raw": data
    }
