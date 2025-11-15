from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    r = client.get('/')
    assert r.status_code == 200
    j = r.json()
    assert j.get('status') == 'ok'

def test_preview_and_crud_flow():
    payload = {"waypoints":[
        {"latitude":40.4168,"longitude":-3.7038,"order":1},
        {"latitude":40.4183,"longitude":-3.7060,"order":2},
        {"latitude":40.4202,"longitude":-3.7050,"order":3}
    ]}
    r = client.post('/api/metrics/preview', json=payload)
    assert r.status_code == 200
    j = r.json()
    assert 'geodesic_total_m' in j
    # create
    r = client.post('/api/routes', json={"name":"pytest route","waypoints":payload["waypoints"]})
    assert r.status_code in (200,201)
    rid = r.json()['id']
    # list
    r = client.get('/api/routes?q=pytest')
    assert r.status_code == 200 and isinstance(r.json(), list)
    # detail
    r = client.get(f'/api/routes/{rid}')
    assert r.status_code == 200 and 'waypoints' in r.json()
    # export geojson
    r = client.get(f'/api/routes/{rid}/geojson?simplify_m=5')
    assert r.status_code == 200
    # export gpx
    r = client.get(f'/api/routes/{rid}/export.gpx')
    assert r.status_code == 200 and 'application/gpx+xml' in r.headers.get('content-type','')
