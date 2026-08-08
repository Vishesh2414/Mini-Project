# ARCHITECTURE.md — TerraSat3D

## 1. System Overview

Five layers: **Client → API → Job Queue → Processing Pipeline (incl. AI) → Data/Storage**.

Processing is async because DEM/imagery fetch + AI inference for a region takes
seconds-to-minutes, not milliseconds — the frontend polls or gets a websocket
update, it never blocks on a single request.

```mermaid
flowchart LR
    subgraph Client
        A[React + Three.js UI]
        B[2D Region Picker - Leaflet]
    end

    subgraph API["Backend API (FastAPI)"]
        C[/POST /regions/]
        D[/GET /regions/:id/status/]
        E[/GET /regions/:id/mesh/]
    end

    subgraph Queue["Job Queue (Celery + Redis)"]
        F[process_region task]
    end

    subgraph Pipeline["Processing Pipeline"]
        G[Data Fetcher]
        H[Depth Refinement - Depth Anything V2]
        I[Landcover Segmentation - SAM2 / classifier]
        J[Mesh Builder - heightmap to GLB]
    end

    subgraph External["External Data Sources"]
        K[SRTM / Copernicus DEM]
        L[Sentinel-2 / Bhuvan LISS-IV]
    end

    subgraph Storage
        M[(Postgres + PostGIS)]
        N[(Object Storage - meshes/tiles)]
    end

    A --> B --> C
    C --> F
    F --> G
    G <--> K
    G <--> L
    G --> H --> J
    G --> I --> J
    J --> N
    F --> M
    A --> D --> M
    A --> E --> N
```

## 2. Components

### 2.1 Frontend (React + Three.js)
- 2D map (Leaflet/Mapbox GL) to draw a bounding box over remote India regions
- Job status polling / websocket for "processing your region..." state
- Three.js viewer: loads returned `.glb`, orbit controls, elevation exaggeration
  slider, land-cover layer toggle
- Pre-baked "demo mode" that loads cached regions instantly — **use this for the
  live SIH demo**, don't rely on live external API latency in front of judges

### 2.2 Backend API (FastAPI)
- `POST /regions` — accepts bbox + region name, enqueues a Celery job, returns job ID
- `GET /regions/{id}/status` — pending / fetching_data / running_ai / building_mesh / done / failed
- `GET /regions/{id}/mesh` — returns signed URL to the `.glb`
- `GET /regions/{id}/metadata` — elevation range, land-cover breakdown, source attribution

Why FastAPI specifically: your AI pipeline is Python (HuggingFace models), so
keeping backend + AI in one language avoids a second service/RPC layer you don't
need for a hackathon timeline.

### 2.3 Job Queue (Celery + Redis)
- One task per region request: fetch → AI enhance → mesh build → store → mark done
- Keeps the API responsive; lets you show a progress bar (good demo optics)
- Redis also doubles as a simple cache for repeated bbox requests

### 2.4 AI / Processing Pipeline — where your real work is
| Stage | Input | Model | Output |
|---|---|---|---|
| Depth refinement | Raw DEM tile + optical image | Depth Anything V2 (pretrained, HF) | Refined/upsampled height map |
| Land-cover segmentation | Optical image (Sentinel-2/LISS bands) | SAM2 or lightweight land-cover classifier | Per-pixel class mask (forest/water/snow/urban/bare) |
| Mesh building | Refined height map + texture + class mask | Custom (numpy/trimesh) | `.glb` textured mesh |

See DESIGN.md §4 for exact model usage and why each is chosen.

### 2.5 External Data Sources
- **Elevation**: SRTM 30m (NASA, global, free), Copernicus DEM GLO-30 (ESA, free),
  Cartosat-1 DEM (ISRO Bhoonidhi, India-specific, free with registration — better
  resolution for India than global datasets)
- **Optical imagery**: Sentinel-2 L2A (Copernicus/AWS, 10m, free), Bhuvan LISS-IV
  (ISRO, 5.8m, India-specific, free with registration)

### 2.6 Storage
- **Postgres + PostGIS**: region metadata, job status, bbox geometry, source
  attribution — PostGIS specifically because you're indexing by geography
- **Object storage** (S3-compatible / local disk for hackathon): cached DEM tiles,
  generated meshes, so repeated requests for the same region are instant

## 3. Deployment (hackathon-scale)

- `docker-compose` with 4 services: frontend, backend, worker, redis+postgres
- Free-tier hosting for the demo: Render/Railway (backend+worker), Vercel
  (frontend), or just run everything on a laptop for the live demo with cached
  regions pre-loaded
- Don't over-invest in cloud infra — judges see the app running, not your AWS bill

## 4. Key Architectural Decisions & Why

- **Async job pipeline, not synchronous request**: region processing genuinely
  takes time; faking synchronicity would mean a spinner with no feedback, which
  reads worse in a demo than a visible progress pipeline.
- **Pretrained models only, no training from scratch**: correct call — you don't
  have satellite-specific labeled 3D ground truth, and a hackathon timeline
  doesn't afford training. Depth Anything V2 and SAM2 are strong zero-shot/general
  models that transfer reasonably to overhead imagery for *relative* depth and
  segmentation (not survey-grade absolute accuracy — be upfront about that in
  your pitch, it reads as technical maturity, not weakness).
- **DEM as ground truth, AI as enhancement layer** rather than "AI predicts 3D from
  a single image": this is the defensible framing. You're not claiming the AI
  invents elevation from nothing; it's refining and stylizing real measured data.
