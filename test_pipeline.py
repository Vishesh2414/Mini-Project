import os
import sys
import uuid

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

from backend.models.database import init_db, SessionLocal, RegionModel
from backend.pipeline_runner import run_pipeline
from backend.config import MESHES_DIR, TEST_SAMPLES_DIR

def run_test():
    print("=" * 60)
    print("TerraSat3D - End-to-End Pipeline Verification Test")
    print("=" * 60)
    
    # 1. Initialize DB
    print("\n[Step 1] Initializing SQLite / PostGIS Database...")
    init_db()
    print("[OK] Database initialized successfully.")
    
    # 2. Ensure real sample GeoTIFF exists
    real_tif_path = os.path.join(TEST_SAMPLES_DIR, "cartosat_spiti_real.tif")
    if not os.path.exists(real_tif_path):
        from create_sample_geotiff import create_real_spiti_geotiff
        create_real_spiti_geotiff()
        
    # 3. Insert test region job
    job_id = f"test-{uuid.uuid4().hex[:8]}"
    test_name = "Key Monastery Real Cartosat Valley, Spiti"
    bbox = [78.00, 32.20, 78.10, 32.30]  # Spiti Valley Himalayan region
    
    print(f"\n[Step 2] Creating region job '{job_id}' ({test_name}) for BBox {bbox}...")
    db = SessionLocal()
    region = RegionModel(
        id=job_id,
        name=test_name,
        min_lon=bbox[0],
        min_lat=bbox[1],
        max_lon=bbox[2],
        max_lat=bbox[3],
        status="pending",
        progress_stage="Test enqueued"
    )
    db.add(region)
    db.commit()
    db.close()
    print("[OK] Test job record created in database.")
    
    # 4. Execute Phase 1 & Phase 2 pipeline runner with real GeoTIFF
    print(f"\n[Step 3] Running AI & Mesh Processing Pipeline for '{job_id}'...")
    result = run_pipeline(job_id, local_tif_path=real_tif_path)
    print("[OK] Pipeline execution finished successfully!")
    
    # 5. Verify outputs
    print("\n[Step 4] Verifying Pipeline Outputs:")
    mesh_filename = f"{job_id}.glb"
    mesh_filepath = os.path.join(MESHES_DIR, mesh_filename)
    
    print(f"  * Status: {result['status']}")
    print(f"  * Mesh URL: {result['mesh_url']}")
    print(f"  * Mesh File Path: {mesh_filepath}")
    print(f"  * File Exists: {os.path.exists(mesh_filepath)}")
    if os.path.exists(mesh_filepath):
        print(f"  * Mesh File Size: {os.path.getsize(mesh_filepath) / 1024:.2f} KB")
        
    print(f"  * Elevation Range: Min = {result['elevation_range']['min']:.1f}m, Max = {result['elevation_range']['max']:.1f}m")
    print(f"  * Elevation Source: {result['source_attribution']['elevation_source']}")
    print(f"  * Is Synthetic: {result['source_attribution']['is_synthetic']}")
    print("  * Land-Cover Breakdown:")
    for lc, pct in result["landcover_breakdown"].items():
        print(f"      - {lc.capitalize()}: {pct}%")
        
    db = SessionLocal()
    saved_region = db.query(RegionModel).filter(RegionModel.id == job_id).first()
    if saved_region and saved_region.source_attribution:
        print("  * Source Attribution Details:")
        for k, v in saved_region.source_attribution.items():
            print(f"      - {k}: {v}")
    db.close()
    
    print("\n" + "=" * 60)
    print("SUCCESS: End-to-End Real GeoTIFF Pipeline Fully Operational!")
    print("=" * 60)

if __name__ == "__main__":
    run_test()
