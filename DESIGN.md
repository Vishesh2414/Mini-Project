# DESIGN.md — TerraSat3D

## 1. User Flow

1. User opens the app, sees a 2D map of India with a few **pre-highlighted remote
   regions** (e.g. a Himalayan valley, a NE India hill district, a Western Ghats
   patch) — these are pre-processed so the demo never waits on live fetch.
2. User either picks a pre-baked region (instant) or draws a custom bbox
   (live pipeline — for the "look, it actually works live" moment).
3. Backend fetches DEM + optical imagery for the bbox, runs the AI pipeline,
   builds the mesh, returns a job ID.
4. Frontend polls status, shows a progress pipeline (fetching → refining depth →
   segmenting land cover → building mesh).
5. On completion, Three.js viewer loads the `.glb`: orbit/zoom, elevation
   exaggeration slider (raw DEM often looks flat at 1:1 vertical scale — 2–3x
   exaggeration reads much better visually and is standard practice in terrain
   viz), land-cover overlay toggle, source/attribution footer.

## 2. Data Sources — Detail

| Source | Resolution | Coverage | Access | Notes |
|---|---|---|---|---|
| SRTM 30m | 30m | Near-global | Free, USGS EarthExplorer / OpenTopography API | Good fallback, well-documented |
| Copernicus DEM GLO-30 | 30m (GLO-90 also avail.) | Global | Free, AWS Open Data / OpenTopography | Slightly newer/cleaner than SRTM in places |
| Cartosat-1 DEM | 30m (10m in places) | India | Free via ISRO Bhoonidhi (registration) | India-specific — use this as primary if you can get access before the deadline; register early, ISRO approval isn't instant |
| Sentinel-2 L2A | 10m | Global | Free, Copernicus Data Space / AWS | Use for optical texture |
| Bhuvan LISS-IV | 5.8m | India | Free, ISRO Bhuvan (registration) | Sharper Indian-specific texture if access comes through in time |

**Practical note:** register for Bhoonidhi/Bhuvan access in week 1 — approval can
take a few days, and SRTM+Sentinel-2 (no registration needed, or fast approval)
should be your guaranteed fallback so the project isn't blocked on ISRO access.

## 3. AI Pipeline — Detail

### 3.1 Depth refinement (Depth Anything V2)
- **Why**: raw 30m DEM is a coarse grid — visually blocky when meshed directly.
  Depth Anything V2 is a strong zero-shot monocular depth model (open, free,
  HuggingFace `transformers` / official repo) that produces a *relative* depth
  map from the optical image alone.
- **How it's used**: not as a replacement for the DEM (that would throw away real
  measured elevation), but to **guide upsampling/sharpening** — blend the
  AI-predicted relative depth (which captures fine surface detail the 30m grid
  misses) with the real DEM values (which anchor absolute scale), e.g. via a
  guided-filter or simple weighted blend, then interpolate the DEM to a finer
  grid using that guidance.
- **Honesty note for your pitch**: Depth Anything V2 is trained on natural/ground
  imagery, not satellite overhead imagery — it will still produce *plausible*
  relative structure on terrain but isn't validated for this domain. Frame it as
  "detail enhancement" not "ground truth depth," and say so if judges ask — this
  is a legitimate design choice, not a flaw, as long as you're clear about it.

### 3.2 Land-cover segmentation
- **Option A (simpler, recommended)**: use a pretrained land-cover classifier /
  index-based thresholding on Sentinel-2 bands (NDVI for vegetation, NDWI for
  water) — not flashy "AI" but fast, reliable, and genuinely accurate since it's
  physics-based on real spectral bands.
- **Option B (more "AI", more demo-impressive)**: SAM2 (Meta, free, pretrained)
  for instance segmentation of the optical image, then classify segments by
  spectral signature. More visually interesting boundaries, more setup work.
- Use segmentation output to: color/texture the mesh by class (forest = green
  texture, water = flat blue plane at elevation 0, snow = white at high
  elevation), which is what makes the final render look intentional rather than
  a flat satellite photo draped over a bump.

### 3.3 Mesh building
- Input: refined height grid + RGB texture + class mask
- Convert height grid → vertex grid → triangulated mesh (numpy + trimesh, or a
  simple custom triangulation — this part is standard, no AI needed)
- UV-map the satellite texture onto the mesh
- Export as `.glb` (glTF binary) — loads directly and efficiently in Three.js

### 3.4 Stretch goals (only if core pipeline is solid with time to spare)
- DEM super-resolution GAN for sharper elevation (search GitHub for pretrained
  weights — several research repos exist; validate license before using)
- A small NeRF/3D Gaussian Splatting demo of one landmark using multiple
  ground-level photos (not satellite) as a "wow" bonus — separate from the main
  pipeline, don't let it block the core deliverable

## 4. API Specification

```
POST   /regions
  body: { name, bbox: [minLon, minLat, maxLon, maxLat] }
  returns: { job_id, status: "pending" }

GET    /regions/{job_id}/status
  returns: { status, progress_stage, error? }

GET    /regions/{job_id}/mesh
  returns: { mesh_url, texture_url, bounds, elevation_range }

GET    /regions/{job_id}/metadata
  returns: { landcover_breakdown: {forest: %, water: %, ...}, sources: [...] }

GET    /regions/demo
  returns: [ { id, name, thumbnail_url, bbox } ]   # pre-cached demo regions
```

## 5. Data Model (Postgres + PostGIS)

```sql
regions (
  id UUID PRIMARY KEY,
  name TEXT,
  bbox GEOGRAPHY(POLYGON),
  status TEXT,                -- pending | fetching | ai_processing | building | done | failed
  mesh_url TEXT,
  elevation_min FLOAT,
  elevation_max FLOAT,
  landcover_breakdown JSONB,
  source_attribution JSONB,
  created_at TIMESTAMP,
  is_demo_region BOOLEAN DEFAULT FALSE
)
```

## 6. Non-Functional Notes

- **Demo reliability > live impressiveness**: pre-process 3–4 striking remote
  regions ahead of time (a Himalayan valley, a NE India range, etc.) and cache
  their meshes. Let judges see one live custom-region run too, but don't gate
  the whole demo on external API latency during judging.
- **Vertical exaggeration by default**: real elevation at true scale looks almost
  flat for most Indian terrain relative to horizontal extent — apply a 2–3x
  exaggeration by default in the viewer, this is standard in terrain
  visualization, not "cheating."
- **Attribution**: display data source credits (ISRO/Copernicus/NASA) in the UI —
  looks professional and is good practice for public geospatial data.
