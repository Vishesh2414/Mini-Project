# ROADMAP.md — TerraSat3D Development Plan

This roadmap outlines the multi-phase implementation strategy for **TerraSat3D**. The target is a fully functional, demo-safe, AI-enhanced 3D terrain reconstruction web application.

---

## 📅 Roadmap Overview

```
Phase 0: Foundation & Access  ──► Phase 1: Core AI & Mesh Pipeline ──► Phase 2: Backend API & Job Queue
                                                                                  │
Phase 5: Final Demo & Pitch   ◄── Phase 4: Integration & Demo Mode ◄── Phase 3: Frontend & 3D Viewer
```

---

## 🚀 Phase 0: Project Setup, Data Registration & Infrastructure Foundation
- [x] Register for ISRO Bhoonidhi account (for Cartosat-1 DEM access).
- [x] Register for ISRO Bhuvan account (for LISS-IV optical imagery).
- [x] Setup Copernicus Data Space / AWS Open Data access for Sentinel-2 L2A & Copernicus DEM GLO-30.
- [x] Verify USGS EarthExplorer / OpenTopography fallback API keys for SRTM 30m.
- [x] Initialize repository structure (`frontend/`, `backend/`, `ai/`, `data/demo_regions/`).
- [x] Setup Python environment & configuration (`requirements.txt`, `backend/config.py`).

---

## 🧠 Phase 1: Core AI & Processing Pipeline (Python Engine)
- [x] **1.1 Data Fetcher (`ai/data_fetcher.py`)**: Bounding-box metric transformer, DEM fetcher & synthetic generator fallback, optical imagery provider.
- [x] **1.2 Depth Refinement Engine (`ai/depth_refine.py`)**: Depth Anything V2 monocular depth integration & DEM height blending.
- [x] **1.3 Landcover Segmentation (`ai/landcover_segment.py`)**: Spectral landcover classification (Forest, Water, Snow, Urban, Bare), percentage breakdown stats, RGBA overlay texture.
- [x] **1.4 Mesh Builder (`ai/mesh_builder.py`)**: 3D terrain triangulation, UV texture mapping, `.glb` glTF binary mesh exporter.

---

## ⚡ Phase 2: Backend API & Asynchronous Task Worker
- [x] **2.1 Database & Models (`backend/models/`)**: SQLAlchemy `RegionModel` schema & Pydantic validation request/response schemas.
- [x] **2.2 Celery Worker Task (`backend/workers/`)**: Background Celery task runner with status progress tracking (`pending` → `fetching_data` → `refining_depth` → `segmenting_landcover` → `building_mesh` → `done`).
- [x] **2.3 FastAPI Routes (`backend/api/`)**: `POST /regions`, `GET /regions/{id}/status`, `GET /regions/{id}/mesh`, `GET /regions/{id}/metadata`, `GET /regions/demo`, and `/static/meshes` static server.

---

## 🎨 Phase 3: Frontend UI & Interactive 3D Viewer
> **Goal**: Build interactive React frontend with 2D region selector and feature-rich 3D viewer.

### 3.1 2D Map & Bounding Box Picker (`frontend/src/components/MapPicker.jsx`)
- [ ] Integrate Leaflet map focused on India.
- [ ] Implement rectangle drawing tool to select target bounding box.
- [ ] Pre-highlight demo regions on map.

### 3.2 3D Terrain Viewer (`frontend/src/components/TerrainViewer.jsx`)
- [ ] Integrate Three.js / R3F `.glb` loader.
- [ ] Add OrbitControls (rotate, pan, zoom).
- [ ] Implement Vertical Exaggeration slider (1x – 5x elevation scale dynamically modifying vertex positions or mesh scale).
- [ ] Add Land-Cover texture overlay toggle.

### 3.3 Dashboard & Progress Tracker
- [ ] Build processing progress bar for live job tracking.
- [ ] Display elevation range (min/max), landcover pie chart, and dataset attribution footer.

---

## 🛡️ Phase 4: Pre-cached Demo Mode & Integration Polish
> **Goal**: Ensure zero-failure demo reliability for judging by pre-baking iconic regions.

- [ ] Pre-process 3–4 striking Indian regions (e.g., Key Monastery Spiti Valley, Munnar Hills, Tawang Monastery).
- [ ] Store pre-generated `.glb` meshes and metadata in `data/demo_regions/`.
- [ ] Add instant "Demo Region" quick-load buttons on the frontend.
- [ ] Implement error handling and graceful fallbacks for live API rate limits.

---

## 🚢 Phase 5: Containerization, Testing & Demo Pitch Prep
> **Goal**: Package app in Docker and prepare presentation artifacts.

- [ ] Finalize `docker-compose.yml` (frontend, backend, worker, redis, postgres).
- [ ] Perform full end-to-end integration testing.
- [ ] Prepare slide deck, architecture diagrams, and live demo script emphasizing AI detail enhancement vs raw DEM.
