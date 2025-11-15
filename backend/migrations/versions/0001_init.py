"""initial schema"""
from alembic import op

revision = '0001_init'
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.execute("""CREATE EXTENSION IF NOT EXISTS postgis""")
    op.execute("""CREATE EXTENSION IF NOT EXISTS pg_trgm""")
    op.execute("""
    CREATE TABLE IF NOT EXISTS routes (
        id SERIAL PRIMARY KEY,
        name VARCHAR(100) NOT NULL,
        created_at TIMESTAMPTZ DEFAULT NOW(),
        total_distance_m DOUBLE PRECISION DEFAULT 0,
        road_distance_m DOUBLE PRECISION,
        road_duration_s DOUBLE PRECISION,
        provider VARCHAR(50),
        provider_status TEXT,
        geom GEOGRAPHY(LineString, 4326)
    )""")
    op.execute("""
    CREATE TABLE IF NOT EXISTS waypoints (
        id SERIAL PRIMARY KEY,
        route_id INTEGER NOT NULL REFERENCES routes(id) ON DELETE CASCADE,
        latitude NUMERIC(10,8) NOT NULL,
        longitude NUMERIC(11,8) NOT NULL,
        order_index INTEGER NOT NULL,
        geom GEOGRAPHY(Point, 4326)
    )""")
    op.execute("""
    CREATE TABLE IF NOT EXISTS route_cost_cache (
        id SERIAL PRIMARY KEY,
        provider VARCHAR(16) NOT NULL,
        profile VARCHAR(32) NOT NULL DEFAULT 'driving',
        coords_hash TEXT NOT NULL,
        total_distance_m DOUBLE PRECISION,
        total_duration_s DOUBLE PRECISION,
        leg_distances_m JSONB,
        leg_durations_s JSONB,
        raw JSONB,
        created_at TIMESTAMPTZ DEFAULT NOW(),
        UNIQUE(provider, profile, coords_hash)
    )""")
    op.execute("""CREATE INDEX IF NOT EXISTS idx_waypoints_route_id ON waypoints(route_id)""")
    op.execute("""CREATE INDEX IF NOT EXISTS idx_routes_geom ON routes USING GIST (geom)""")
    op.execute("""CREATE INDEX IF NOT EXISTS idx_waypoints_geom ON waypoints USING GIST (geom)""")
    op.execute("""CREATE INDEX IF NOT EXISTS idx_routes_name_trgm ON routes USING GIN (name gin_trgm_ops)""")
    op.execute("""CREATE INDEX IF NOT EXISTS idx_cache_lookup ON route_cost_cache(provider, profile, coords_hash)""")
def downgrade():
    pass
