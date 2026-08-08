import os
import sys
import uuid

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

from backend.models.database import init_db, SessionLocal, RegionModel
from backend.pipeline_runner import run_pipeline
from backend.config import MESHES_DIR

def run_real_geotiff_test():
    print("=" * 60)
    print("TerraSat3D - Real GeoTIFF DEM Pipeline Verification Test")
    print("=" * 60)
    
    init_db()
    
    tif_path = os.path.abspath("data/test_samples/cartosat_spiti_real.tif")
    assert os.path.exists(tif_path), f"GeoTIFF file missing at {tif_path}"
    
    job_id = f"real-geotiff-{uuid.uuid4().hex[:8]}"
    test_name = "Key Monastery Real Cartosat DEM Test"
    bbox = [78.00, 32.20, 78.10, 32.30]
    
    print(f"\n[Step 1] Creating job '{job_id}' using real GeoTIFF: {tif_path}...")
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
    
    print(f"\n[Step 2] Executing pipeline with real local GeoTIFF file...")
    result = run_pipeline(job_id, local_tif_path=tif_path)
    
    print("\n[Step 3] Verifying Pipeline Outputs:")
    mesh_filename = f"{job_id}.glb"
    mesh_filepath = os.path.join(MESHES_DIR, mesh_filename)
    
    print(f"  * Status: {result['status']}")
    print(f"  * Mesh URL: {result['mesh_url']}")
    print(f"  * File Exists: {os.path.exists(mesh_filepath)}")
    print(f"  * Mesh File Size: {os.path.getsize(mesh_filepath) / 1024:.2f} KB")
    print(f"  * Real Elevation Min: {result['elevation_range']['min']:.1f}m")
    print(f"  * Real Elevation Max: {result['elevation_range']['max']:.1f}m")
    print(f"  * Elevation Source: {result['source_attribution']['elevation_source']}")
    print(f"  * Is Synthetic: {result['source_attribution']['is_synthetic']}")
    
    assert result['source_attribution']['is_synthetic'] is False, "Pipeline used synthetic data!"
    assert result['elevation_range']['min'] >= 3700.0, "Elevation min out of expected range!"
    assert result['elevation_range']['max'] <= 5500.0, "Elevation max out of expected range!"
    
    print("\n" + "=" * 60)
    print("VERIFIED PASS: Real GeoTIFF Loaded & Processed Successfully!")
    print("=" * 60)

if __name__ == "__main__":
    run_real_geotiff_test()
