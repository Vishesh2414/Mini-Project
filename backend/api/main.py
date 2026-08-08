from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.config import MESHES_DIR
from backend.models.database import init_db
from backend.api.routes import router as regions_router

# Initialize database tables on startup
init_db()

app = FastAPI(
    title="TerraSat3D API",
    description="AI-Assisted 3D Terrain Reconstruction Engine for Remote India",
    version="1.0.0"
)

# CORS Middleware setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static folder for serving generated .glb mesh files
app.mount("/static/meshes", StaticFiles(directory=str(MESHES_DIR)), name="meshes")

# Include Router
app.include_router(regions_router)

@app.get("/")
def root():
    return {
        "service": "TerraSat3D API Server",
        "version": "1.0.0",
        "documentation": "/docs"
    }
