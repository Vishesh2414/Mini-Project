import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

from fastapi.testclient import TestClient
from backend.api.main import app

def test_api_endpoints():
    print("=" * 60)
    print("TerraSat3D - FastAPI Endpoint Verification Test")
    print("=" * 60)
    
    client = TestClient(app)
    
    # 1. Root / docs
    resp = client.get("/")
    assert resp.status_code == 200, f"Root endpoint failed: {resp.text}"
    print("[OK] GET / -> 200 OK")
    
    # 2. Demo regions
    resp = client.get("/regions/demo")
    assert resp.status_code == 200, f"Demo regions failed: {resp.text}"
    demos = resp.json()
    print(f"[OK] GET /regions/demo -> 200 OK (Returned {len(demos)} demo regions)")
    for d in demos:
        print(f"      - {d['name']} ({d['id']})")
        
    # 3. Create Region Job
    payload = {
        "name": "Munnar Tea Hills Test",
        "bbox": [77.00, 10.00, 77.10, 10.10]
    }
    resp = client.post("/regions", json=payload)
    assert resp.status_code == 201, f"POST /regions failed: {resp.text}"
    created = resp.json()
    job_id = created["job_id"]
    print(f"[OK] POST /regions -> 201 Created (job_id: '{job_id}')")
    
    # 4. GET Status
    resp = client.get(f"/regions/{job_id}/status")
    assert resp.status_code == 200, f"GET status failed: {resp.text}"
    status_data = resp.json()
    print(f"[OK] GET /regions/{job_id}/status -> Status: '{status_data['status']}'")
    
    # 5. GET Metadata
    resp = client.get(f"/regions/{job_id}/metadata")
    assert resp.status_code == 200, f"GET metadata failed: {resp.text}"
    meta = resp.json()
    print(f"[OK] GET /regions/{job_id}/metadata -> BBox: {meta['bbox']}")
    
    print("\n" + "=" * 60)
    print("SUCCESS: All FastAPI REST Endpoints Verified & Working!")
    print("=" * 60)

if __name__ == "__main__":
    test_api_endpoints()
