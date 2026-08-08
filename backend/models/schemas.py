from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
import datetime

class BoundingBox(BaseModel):
    min_lon: float = Field(..., example=77.50, description="Minimum Longitude")
    min_lat: float = Field(..., example=32.00, description="Minimum Latitude")
    max_lon: float = Field(..., example=77.60, description="Maximum Longitude")
    max_lat: float = Field(..., example=32.10, description="Maximum Latitude")

class RegionCreateRequest(BaseModel):
    name: str = Field(..., example="Key Monastery Spiti Valley", description="Region Name")
    bbox: List[float] = Field(..., example=[77.50, 32.00, 77.60, 32.10], description="[min_lon, min_lat, max_lon, max_lat]")

class RegionCreateResponse(BaseModel):
    job_id: str
    name: str
    status: str
    message: str

class RegionStatusResponse(BaseModel):
    job_id: str
    name: str
    status: str
    progress_stage: str
    error_message: Optional[str] = None
    created_at: datetime.datetime

class RegionMeshResponse(BaseModel):
    job_id: str
    name: str
    mesh_url: str
    elevation_min: Optional[float] = None
    elevation_max: Optional[float] = None

class RegionMetadataResponse(BaseModel):
    job_id: str
    name: str
    bbox: List[float]
    elevation_range: Dict[str, float]
    landcover_breakdown: Optional[Dict[str, float]] = None
    source_attribution: Optional[Dict[str, Any]] = None

class DemoRegionItem(BaseModel):
    id: str
    name: str
    bbox: List[float]
    mesh_url: str
    elevation_min: float
    elevation_max: float
    landcover_breakdown: Dict[str, float]
