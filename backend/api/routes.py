import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, status
from sqlalchemy.orm import Session

from backend.models.database import get_db, RegionModel
from backend.models.schemas import (
    RegionCreateRequest,
    RegionCreateResponse,
    RegionStatusResponse,
    RegionMeshResponse,
    RegionMetadataResponse,
    DemoRegionItem
)
from backend.pipeline_runner import run_pipeline

router = APIRouter(prefix="/regions", tags=["Regions"])

@router.post("", response_model=RegionCreateResponse, status_code=status.HTTP_201_CREATED)
def create_region(
    payload: RegionCreateRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    if len(payload.bbox) != 4:
        raise HTTPException(status_code=400, detail="bbox must be a list of 4 floats: [min_lon, min_lat, max_lon, max_lat]")
        
    job_id = str(uuid.uuid4())
    region = RegionModel(
        id=job_id,
        name=payload.name,
        min_lon=payload.bbox[0],
        min_lat=payload.bbox[1],
        max_lon=payload.bbox[2],
        max_lat=payload.bbox[3],
        status="pending",
        progress_stage="Enqueued in job queue"
    )
    db.add(region)
    db.commit()
    db.refresh(region)
    
    # Try enqueuing to Celery worker task; if Celery/Redis is unconfigured, fallback to FastAPI background task
    try:
        from backend.workers.tasks import process_region_task
        process_region_task.delay(job_id)
    except Exception:
        # FastAPI background task fallback (runs pipeline asynchronously)
        background_tasks.add_task(run_pipeline, job_id)
        
    return RegionCreateResponse(
        job_id=job_id,
        name=region.name,
        status=region.status,
        message="Region processing job successfully enqueued."
    )

@router.get("/demo", response_model=List[DemoRegionItem])
def get_demo_regions(db: Session = Depends(get_db)):
    demos = db.query(RegionModel).filter(RegionModel.is_demo_region == True).all()
    
    # If DB doesn't have demo regions yet, provide built-in demo items
    if not demos:
        return [
            DemoRegionItem(
                id="demo-spiti-valley",
                name="Key Monastery, Spiti Valley (Himalayas)",
                bbox=[78.00, 32.20, 78.10, 32.30],
                mesh_url="/static/meshes/demo-spiti.glb",
                elevation_min=3800.0,
                elevation_max=4600.0,
                landcover_breakdown={"snow": 25.0, "bare": 55.0, "forest": 10.0, "water": 10.0}
            ),
            DemoRegionItem(
                id="demo-munnar-ghats",
                name="Munnar Tea Hills, Western Ghats",
                bbox=[77.00, 10.00, 77.10, 10.10],
                mesh_url="/static/meshes/demo-munnar.glb",
                elevation_min=1400.0,
                elevation_max=2695.0,
                landcover_breakdown={"forest": 70.0, "bare": 15.0, "urban": 5.0, "water": 10.0}
            ),
            DemoRegionItem(
                id="demo-tawang-ne",
                name="Tawang Valley, Arunachal Pradesh",
                bbox=[91.80, 27.50, 91.90, 27.60],
                mesh_url="/static/meshes/demo-tawang.glb",
                elevation_min=2800.0,
                elevation_max=4100.0,
                landcover_breakdown={"forest": 50.0, "snow": 20.0, "bare": 20.0, "water": 10.0}
            )
        ]
        
    return [
        DemoRegionItem(
            id=d.id,
            name=d.name,
            bbox=[d.min_lon, d.min_lat, d.max_lon, d.max_lat],
            mesh_url=d.mesh_url or "",
            elevation_min=d.elevation_min or 0.0,
            elevation_max=d.elevation_max or 0.0,
            landcover_breakdown=d.landcover_breakdown or {}
        )
        for d in demos
    ]

@router.get("/{job_id}/status", response_model=RegionStatusResponse)
def get_region_status(job_id: str, db: Session = Depends(get_db)):
    region = db.query(RegionModel).filter(RegionModel.id == job_id).first()
    if not region:
        raise HTTPException(status_code=404, detail=f"Region job '{job_id}' not found.")
        
    return RegionStatusResponse(
        job_id=region.id,
        name=region.name,
        status=region.status,
        progress_stage=region.progress_stage,
        error_message=region.error_message,
        created_at=region.created_at
    )

@router.get("/{job_id}/mesh", response_model=RegionMeshResponse)
def get_region_mesh(job_id: str, db: Session = Depends(get_db)):
    region = db.query(RegionModel).filter(RegionModel.id == job_id).first()
    if not region:
        raise HTTPException(status_code=404, detail=f"Region job '{job_id}' not found.")
        
    if region.status != "done" or not region.mesh_url:
        raise HTTPException(status_code=400, detail=f"Mesh not ready. Current status: '{region.status}' ({region.progress_stage})")
        
    return RegionMeshResponse(
        job_id=region.id,
        name=region.name,
        mesh_url=region.mesh_url,
        elevation_min=region.elevation_min,
        elevation_max=region.elevation_max
    )

@router.get("/{job_id}/metadata", response_model=RegionMetadataResponse)
def get_region_metadata(job_id: str, db: Session = Depends(get_db)):
    region = db.query(RegionModel).filter(RegionModel.id == job_id).first()
    if not region:
        raise HTTPException(status_code=404, detail=f"Region job '{job_id}' not found.")
        
    return RegionMetadataResponse(
        job_id=region.id,
        name=region.name,
        bbox=[region.min_lon, region.min_lat, region.max_lon, region.max_lat],
        elevation_range={"min": region.elevation_min or 0.0, "max": region.elevation_max or 0.0},
        landcover_breakdown=region.landcover_breakdown,
        source_attribution=region.source_attribution
    )
