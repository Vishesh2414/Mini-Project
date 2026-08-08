import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Storage configuration
STORAGE_DIR = Path(os.getenv("STORAGE_DIR", BASE_DIR / "storage"))
MESHES_DIR = STORAGE_DIR / "meshes"
DEMO_DIR = BASE_DIR / "data" / "demo_regions"
TEST_SAMPLES_DIR = BASE_DIR / "data" / "test_samples"

# Ensure storage & data directories exist
STORAGE_DIR.mkdir(parents=True, exist_ok=True)
MESHES_DIR.mkdir(parents=True, exist_ok=True)
DEMO_DIR.mkdir(parents=True, exist_ok=True)
TEST_SAMPLES_DIR.mkdir(parents=True, exist_ok=True)

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{STORAGE_DIR / 'terrasat3d.db'}")

# Redis configuration
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# Data API & Local File configuration
ISRO_BHOONIDHI_API_KEY = os.getenv("ISRO_BHOONIDHI_API_KEY", "")
OPENTOPOGRAPHY_API_KEY = os.getenv("OPENTOPOGRAPHY_API_KEY", "")
SENTINEL_API_KEY = os.getenv("SENTINEL_API_KEY", "")
LOCAL_DEM_PATH = os.getenv("LOCAL_DEM_PATH", "")

# Processing defaults
DEFAULT_MESH_GRID_SIZE = int(os.getenv("DEFAULT_MESH_GRID_SIZE", "128"))
USE_SYNTHETIC_FALLBACK = os.getenv("USE_SYNTHETIC_FALLBACK", "True").lower() in ("true", "1", "yes")
