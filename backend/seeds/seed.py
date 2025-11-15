import os
from sqlalchemy import create_engine, text

DB_URL = os.getenv("DATABASE_URL", "postgresql+psycopg://routeplanner:routeplanner@localhost:5432/routeplanner")
engine = create_engine(DB_URL, future=True)

def upsert_route(conn, name, pts):
    exists = conn.execute(text("SELECT id FROM routes WHERE name = :name"), {"name": name}).first()
    if exists:
        print(f"Seed: '{name}' already exists")
        return

    rid = conn.execute(text("INSERT INTO routes(name) VALUES (:name) RETURNING id"), {"name": name}).scalar_one()
    for i, (lat, lng) in enumerate(pts, start=1):
        conn.execute(
            text("""
                INSERT INTO waypoints(route_id, latitude, longitude, order_index, geom)
                VALUES (:rid, :lat, :lng, :ord, ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography)
            """),
            {"rid": rid, "lat": lat, "lng": lng, "ord": i},
        )

    conn.execute(text("""
        WITH ordered AS (
          SELECT w.geom::geometry AS g
          FROM waypoints w
          WHERE w.route_id = :rid
          ORDER BY w.order_index
        )
        UPDATE routes
        SET geom = (SELECT ST_MakeLine(g)::geography FROM ordered),
            total_distance_m = (SELECT ST_Length(ST_MakeLine(g)::geography) FROM ordered)
        WHERE id = :rid
    """), {"rid": rid})

    print(f"Seed: inserted '{name}'")

def ensure_seed():
    with engine.begin() as conn:
        # existing sample
        upsert_route(conn, "Sample Madrid Loop", [
            (40.4168, -3.7038),
            (40.4183, -3.7060),
            (40.4202, -3.7050),
        ])

        # NEW: 4 example routes
        upsert_route(conn, "Retiro Park Loop", [
            (40.4153, -3.6834),
            (40.4128, -3.6810),
            (40.4108, -3.6839),
            (40.4120, -3.6900),
            (40.4150, -3.6880),
        ])

        upsert_route(conn, "Gran Vía to Royal Palace", [
            (40.4203, -3.7058),
            (40.4191, -3.7074),
            (40.4181, -3.7103),
            (40.4179, -3.7133),
            (40.4179, -3.7143),
        ])

        upsert_route(conn, "Salamanca Stroll", [
            (40.4297, -3.6861),
            (40.4271, -3.6818),
            (40.4260, -3.6760),
            (40.4302, -3.6767),
            (40.4320, -3.6805),
        ])

        upsert_route(conn, "Manzanares Riverside", [
            (40.4094, -3.7204),
            (40.4052, -3.7185),
            (40.4008, -3.7201),
            (40.3972, -3.7227),
            (40.3942, -3.7260),
        ])

if __name__ == "__main__":
    ensure_seed()
