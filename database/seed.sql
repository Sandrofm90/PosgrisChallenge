DO $$
DECLARE r_id INT;
BEGIN
  -- keep the original sample
  IF NOT EXISTS (SELECT 1 FROM routes WHERE name = 'Sample Madrid Loop') THEN
    INSERT INTO routes (name) VALUES ('Sample Madrid Loop') RETURNING id INTO r_id;
    INSERT INTO waypoints (route_id, latitude, longitude, order_index, geom) VALUES
      (r_id, 40.4168, -3.7038, 1, ST_SetSRID(ST_MakePoint(-3.7038, 40.4168), 4326)::geography),
      (r_id, 40.4183, -3.7060, 2, ST_SetSRID(ST_MakePoint(-3.7060, 40.4183), 4326)::geography),
      (r_id, 40.4202, -3.7050, 3, ST_SetSRID(ST_MakePoint(-3.7050, 40.4202), 4326)::geography),
      (r_id, 40.4192, -3.7000, 4, ST_SetSRID(ST_MakePoint(-3.7000, 40.4192), 4326)::geography);

    WITH ordered AS (
      SELECT w.geom::geometry AS g
      FROM waypoints w WHERE w.route_id = r_id ORDER BY w.order_index
    )
    UPDATE routes SET
      geom = (SELECT ST_MakeLine(g)::geography FROM ordered),
      total_distance_m = (SELECT ST_Length(ST_MakeLine(g)::geography) FROM ordered)
    WHERE id = r_id;
  END IF;

  -- NEW 1: Retiro Park Loop
  IF NOT EXISTS (SELECT 1 FROM routes WHERE name = 'Retiro Park Loop') THEN
    INSERT INTO routes (name) VALUES ('Retiro Park Loop') RETURNING id INTO r_id;
    INSERT INTO waypoints (route_id, latitude, longitude, order_index, geom) VALUES
      (r_id, 40.4153, -3.6834, 1, ST_SetSRID(ST_MakePoint(-3.6834, 40.4153), 4326)::geography),
      (r_id, 40.4128, -3.6810, 2, ST_SetSRID(ST_MakePoint(-3.6810, 40.4128), 4326)::geography),
      (r_id, 40.4108, -3.6839, 3, ST_SetSRID(ST_MakePoint(-3.6839, 40.4108), 4326)::geography),
      (r_id, 40.4120, -3.6900, 4, ST_SetSRID(ST_MakePoint(-3.6900, 40.4120), 4326)::geography),
      (r_id, 40.4150, -3.6880, 5, ST_SetSRID(ST_MakePoint(-3.6880, 40.4150), 4326)::geography);

    WITH ordered AS (
      SELECT w.geom::geometry AS g
      FROM waypoints w WHERE w.route_id = r_id ORDER BY w.order_index
    )
    UPDATE routes SET
      geom = (SELECT ST_MakeLine(g)::geography FROM ordered),
      total_distance_m = (SELECT ST_Length(ST_MakeLine(g)::geography) FROM ordered)
    WHERE id = r_id;
  END IF;

  -- NEW 2: Gran Vía to Royal Palace
  IF NOT EXISTS (SELECT 1 FROM routes WHERE name = 'Gran Vía to Royal Palace') THEN
    INSERT INTO routes (name) VALUES ('Gran Vía to Royal Palace') RETURNING id INTO r_id;
    INSERT INTO waypoints (route_id, latitude, longitude, order_index, geom) VALUES
      (r_id, 40.4203, -3.7058, 1, ST_SetSRID(ST_MakePoint(-3.7058, 40.4203), 4326)::geography),
      (r_id, 40.4191, -3.7074, 2, ST_SetSRID(ST_MakePoint(-3.7074, 40.4191), 4326)::geography),
      (r_id, 40.4181, -3.7103, 3, ST_SetSRID(ST_MakePoint(-3.7103, 40.4181), 4326)::geography),
      (r_id, 40.4179, -3.7133, 4, ST_SetSRID(ST_MakePoint(-3.7133, 40.4179), 4326)::geography),
      (r_id, 40.4179, -3.7143, 5, ST_SetSRID(ST_MakePoint(-3.7143, 40.4179), 4326)::geography);

    WITH ordered AS (
      SELECT w.geom::geometry AS g
      FROM waypoints w WHERE w.route_id = r_id ORDER BY w.order_index
    )
    UPDATE routes SET
      geom = (SELECT ST_MakeLine(g)::geography FROM ordered),
      total_distance_m = (SELECT ST_Length(ST_MakeLine(g)::geography) FROM ordered)
    WHERE id = r_id;
  END IF;

  -- NEW 3: Salamanca Stroll
  IF NOT EXISTS (SELECT 1 FROM routes WHERE name = 'Salamanca Stroll') THEN
    INSERT INTO routes (name) VALUES ('Salamanca Stroll') RETURNING id INTO r_id;
    INSERT INTO waypoints (route_id, latitude, longitude, order_index, geom) VALUES
      (r_id, 40.4297, -3.6861, 1, ST_SetSRID(ST_MakePoint(-3.6861, 40.4297), 4326)::geography),
      (r_id, 40.4271, -3.6818, 2, ST_SetSRID(ST_MakePoint(-3.6818, 40.4271), 4326)::geography),
      (r_id, 40.4260, -3.6760, 3, ST_SetSRID(ST_MakePoint(-3.6760, 40.4260), 4326)::geography),
      (r_id, 40.4302, -3.6767, 4, ST_SetSRID(ST_MakePoint(-3.6767, 40.4302), 4326)::geography),
      (r_id, 40.4320, -3.6805, 5, ST_SetSRID(ST_MakePoint(-3.6805, 40.4320), 4326)::geography);

    WITH ordered AS (
      SELECT w.geom::geometry AS g
      FROM waypoints w WHERE w.route_id = r_id ORDER BY w.order_index
    )
    UPDATE routes SET
      geom = (SELECT ST_MakeLine(g)::geography FROM ordered),
      total_distance_m = (SELECT ST_Length(ST_MakeLine(g)::geography) FROM ordered)
    WHERE id = r_id;
  END IF;

  -- NEW 4: Manzanares Riverside
  IF NOT EXISTS (SELECT 1 FROM routes WHERE name = 'Manzanares Riverside') THEN
    INSERT INTO routes (name) VALUES ('Manzanares Riverside') RETURNING id INTO r_id;
    INSERT INTO waypoints (route_id, latitude, longitude, order_index, geom) VALUES
      (r_id, 40.4094, -3.7204, 1, ST_SetSRID(ST_MakePoint(-3.7204, 40.4094), 4326)::geography),
      (r_id, 40.4052, -3.7185, 2, ST_SetSRID(ST_MakePoint(-3.7185, 40.4052), 4326)::geography),
      (r_id, 40.4008, -3.7201, 3, ST_SetSRID(ST_MakePoint(-3.7201, 40.4008), 4326)::geography),
      (r_id, 40.3972, -3.7227, 4, ST_SetSRID(ST_MakePoint(-3.7227, 40.3972), 4326)::geography),
      (r_id, 40.3942, -3.7260, 5, ST_SetSRID(ST_MakePoint(-3.7260, 40.3942), 4326)::geography);

    WITH ordered AS (
      SELECT w.geom::geometry AS g
      FROM waypoints w WHERE w.route_id = r_id ORDER BY w.order_index
    )
    UPDATE routes SET
      geom = (SELECT ST_MakeLine(g)::geography FROM ordered),
      total_distance_m = (SELECT ST_Length(ST_MakeLine(g)::geography) FROM ordered)
    WHERE id = r_id;
  END IF;
END$$;
