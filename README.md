# TerraSat3D — AI-Assisted 3D Terrain Reconstruction for Remote India

> Rename freely — this is a placeholder project name.

## Problem Statement

Large parts of remote India — Himalayan valleys, Northeastern hill districts, tribal
belts, forested terrain — have poor ground-level mapping data. Planners, disaster
response teams, and infrastructure surveyors often rely on flat 2D satellite imagery
or low-resolution elevation data that is hard to interpret without GIS expertise.

TerraSat3D lets a user pick a region of remote India on a map and get back an
**interactive, textured 3D terrain model** of that region — built from real public
satellite/elevation data and enhanced with AI so it's actually legible (sharper
elevation detail, land-cover-aware texturing) instead of a blocky raw DEM.

## Why this isn't "just a 3D viewer"

Raw open elevation data (SRTM/Copernicus DEM) is 30m resolution and visually coarse.
The AI layer is what turns "a government dataset displayed in a browser" into
something worth demoing:

- **Monocular depth refinement** (Depth Anything V2) sharpens terrain detail using
  cues from the optical image, beyond what the raw 30m DEM grid contains.
- **Semantic land-cover segmentation** (SAM2 / land-cover classifier) identifies
  forest, water, snow, and built-up areas so the mesh can be shaded/textured
  realistically instead of drab flat satellite colors.
- Output is usable, not just pretty: exportable mesh (GLB), elevation profile,
  land-cover breakdown per region.

## Core Features

- Pick-a-region UI (2D map, draw a bounding box over remote India)
- Backend pipeline fetches DEM + optical imagery for that region automatically
- AI-enhanced depth + land-cover segmentation
- Textured 3D terrain mesh rendered in-browser (Three.js), rotate/pan/zoom,
  toggle elevation exaggeration, toggle land-cover overlay
- Export mesh as `.glb`
- Pre-cached demo regions so the live demo doesn't depend on live API latency

## Tech Stack (proposed — see ARCHITECTURE.md)

- Frontend: React + Three.js (+ Leaflet for the 2D picker)
- Backend: FastAPI (Python) — natural fit since the AI stack is Python
- Job queue: Celery + Redis (region processing is slow, don't block requests)
- AI models: Depth Anything V2, SAM2 / land-cover classifier (all free, pretrained,
  run via HuggingFace `transformers` or ONNX)
- Data sources: SRTM 30m / Copernicus DEM GLO-30, Cartosat-1 DEM (ISRO Bhoonidhi),
  Sentinel-2 L2A, Bhuvan LISS-IV
- Storage: Postgres + PostGIS (region metadata), object storage for cached meshes

## Project Structure (suggested)

```
terrasat3d/
├── frontend/               # React app
├── backend/
│   ├── api/                # FastAPI routes
│   ├── pipeline/           # data fetch + AI processing (see DESIGN.md)
│   ├── workers/            # Celery tasks
│   └── models/             # DB models
├── ai/
│   ├── depth_refine.py
│   ├── landcover_segment.py
│   └── mesh_builder.py
├── data/
│   └── demo_regions/       # pre-processed regions for live demo fallback
├── docs/
│   ├── README.md
│   ├── ARCHITECTURE.md
│   └── DESIGN.md
└── docker-compose.yml
```

## Getting Started

```bash
git clone <repo>
cd terrasat3d
docker-compose up --build
```

Frontend: `http://localhost:3000` · Backend API docs: `http://localhost:8000/docs`

## Roadmap

See the roadmap shared alongside these docs (or add a `ROADMAP.md` if you want it
versioned in-repo).

## Team / Credits

- Data: ISRO Bhoonidhi, Bhuvan, Copernicus/ESA, NASA SRTM
- Models: Depth Anything V2 (LiheYoung et al.), Segment Anything 2 (Meta AI)
