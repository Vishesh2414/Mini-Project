import datetime
import uuid
import json
from sqlalchemy import create_engine, Column, String, Float, Boolean, DateTime, Text, JSON
from sqlalchemy.orm import declarative_base, sessionmaker

from backend.config import DATABASE_URL

# Create Engine
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, echo=False)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class RegionModel(Base):
    __tablename__ = "regions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False)
    min_lon = Column(Float, nullable=False)
    min_lat = Column(Float, nullable=False)
    max_lon = Column(Float, nullable=False)
    max_lat = Column(Float, nullable=False)
    
    # Processing Status: pending | fetching_data | refining_depth | segmenting_landcover | building_mesh | done | failed
    status = Column(String(50), default="pending", nullable=False)
    progress_stage = Column(String(100), default="Queued", nullable=False)
    error_message = Column(Text, nullable=True)
    
    # Result artifacts
    mesh_url = Column(String(500), nullable=True)
    elevation_min = Column(Float, nullable=True)
    elevation_max = Column(Float, nullable=True)
    landcover_breakdown = Column(JSON, nullable=True)
    source_attribution = Column(JSON, nullable=True)
    
    is_demo_region = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

def init_db():
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
