import os
import json
from typing import Dict, Any, Tuple
from sqlalchemy.orm import Session

from backend.config import MESHES_DIR, OPENTOPOGRAPHY_API_KEY, LOCAL_DEM_PATH
from backend.models.database import SessionLocal, RegionModel
from ai.data_fetcher import wgs84_to_metric_bounds, fetch_dem_tile, fetch_optical_imagery
from ai.depth_refine import refine_elevation
from ai.landcover_segment import segment_landcover
from ai.mesh_builder import build_3d_mesh

def update_region_status(db: Session, job_id: str, status: str, stage: str, error_msg: str = None):
    region = db.query(RegionModel).filter(RegionModel.id == job_id).first()
    if region:
        region.status = status
        region.progress_stage = stage
        if error_msg:
            region.error_message = error_msg
        db.commit()

def run_pipeline(job_id: str, local_tif_path: str = None) -> Dict[str, Any]:
    """
    Executes Phase 1 pipeline sequentially for job_id and saves mesh to storage/meshes/{job_id}.glb.
    Updates DB status dynamically.
    """
    db: Session = SessionLocal()
    try:
        region = db.query(RegionModel).filter(RegionModel.id == job_id).first()
        if not region:
            raise ValueError(f"Job {job_id} not found in database.")
            
        bbox = (region.min_lon, region.min_lat, region.max_lon, region.max_lat)
        tif_file = local_tif_path or LOCAL_DEM_PATH
        
        # 1. Metric Conversion & Fetching Data
        update_region_status(db, job_id, "fetching_data", "Fetching DEM & Sentinel Satellite Imagery...")
        metric_bounds = wgs84_to_metric_bounds(bbox)
        
        dem, dem_meta = fetch_dem_tile(bbox, grid_size=128, api_key=OPENTOPOGRAPHY_API_KEY, local_tif_path=tif_file)
        optical_img = fetch_optical_imagery(bbox, dem, img_size=512)
        
        # 2. Depth Refinement (Depth Anything V2)
        update_region_status(db, job_id, "refining_depth", "Enhancing Micro-Terrain Depth (Depth Anything V2)...")
        refined_dem = refine_elevation(dem, optical_img, blend_factor=0.15)
        
        # 3. Landcover Segmentation
        update_region_status(db, job_id, "segmenting_landcover", "Segmenting Land-Cover & Spectral Bands...")
        mask, breakdown, color_overlay = segment_landcover(optical_img, refined_dem)
        
        # 4. Mesh Building (.glb)
        update_region_status(db, job_id, "building_mesh", "Generating 3D Triangulated Mesh (.glb)...")
        mesh_filename = f"{job_id}.glb"
        mesh_filepath = os.path.join(MESHES_DIR, mesh_filename)
        
        mesh_info = build_3d_mesh(
            heightmap=refined_dem,
            metric_bounds=metric_bounds,
            texture_img=optical_img,
            output_path=mesh_filepath,
            elevation_exaggeration=1.5  # 1.5x vertical exaggeration
        )
        
        # 5. Save Final Results to DB
        region.status = "done"
        region.progress_stage = "Completed successfully"
        region.mesh_url = f"/static/meshes/{mesh_filename}"
        region.elevation_min = mesh_info["elevation_min"]
        region.elevation_max = mesh_info["elevation_max"]
        region.landcover_breakdown = breakdown
        region.source_attribution = {
            "elevation_source": dem_meta.get("source", "Copernicus DEM GLO-30"),
            "optical_source": "Sentinel-2 L2A / ArcGIS World Imagery",
            "depth_model": "Depth Anything V2 (LiheYoung et al., HF)",
            "is_synthetic": dem_meta.get("is_synthetic", False)
        }
        db.commit()
        
        return {
            "job_id": job_id,
            "status": "done",
            "mesh_url": region.mesh_url,
            "elevation_range": {"min": region.elevation_min, "max": region.elevation_max},
            "landcover_breakdown": breakdown,
            "source_attribution": region.source_attribution
        }
        
    except Exception as e:
        db.rollback()
        update_region_status(db, job_id, "failed", f"Pipeline error: {str(e)}", error_msg=str(e))
        raise e
    finally:
        db.close()
