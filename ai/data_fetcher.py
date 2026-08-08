import os
import math
import numpy as np
from PIL import Image, ImageFilter
import requests
from typing import Tuple, Dict, Any, Optional

def wgs84_to_metric_bounds(bbox: Tuple[float, float, float, float]) -> Dict[str, float]:
    """
    Transforms WGS84 bbox [min_lon, min_lat, max_lon, max_lat] to approximate metric dimensions.
    """
    min_lon, min_lat, max_lon, max_lat = bbox
    center_lat = (min_lat + max_lat) / 2.0
    
    # 1 degree lat approx 111,000 meters
    lat_meters = (max_lat - min_lat) * 111000.0
    # 1 degree lon approx 111,000 * cos(center_lat) meters
    lon_meters = (max_lon - min_lon) * 111000.0 * math.cos(math.radians(center_lat))
    
    return {
        "width_m": abs(lon_meters),
        "height_m": abs(lat_meters),
        "center_lon": (min_lon + max_lon) / 2.0,
        "center_lat": center_lat,
        "bbox": bbox
    }

def generate_synthetic_dem(bbox: Tuple[float, float, float, float], grid_size: int = 128) -> np.ndarray:
    """
    Generates a realistic multi-frequency terrain heightmap for fallback/offline use.
    Uses multi-octave sinusoidal & fractal noise to model mountain ridges, valleys, and slopes.
    """
    min_lon, min_lat, max_lon, max_lat = bbox
    
    # Base regional elevation based on lat (Himalayas high north, Ghats/hills south)
    base_elevation = 500.0 + (min_lat - 8.0) * 120.0  
    if min_lat > 28.0:  # Himalayan region
        base_elevation += 2500.0
        
    x = np.linspace(-3, 3, grid_size)
    y = np.linspace(-3, 3, grid_size)
    X, Y = np.meshgrid(x, y)
    
    # Multi-octave terrain synthesis
    octave1 = np.sin(X * 1.5) * np.cos(Y * 1.5) * 800.0
    octave2 = np.sin(X * 4.0 + 1.2) * np.sin(Y * 3.5 - 0.8) * 350.0
    octave3 = np.cos(X * 8.0) * np.sin(Y * 8.0) * 120.0
    ridge = np.abs(np.sin(X * 2.0 + Y * 2.0)) * 600.0
    valley = -np.exp(-(X**2 + Y**2) / 2.0) * 400.0
    
    heightmap = base_elevation + octave1 + octave2 + octave3 + ridge + valley
    heightmap = np.clip(heightmap, 100.0, 8848.0)
    return heightmap

def load_local_geotiff_dem(tif_path: str, grid_size: int = 128) -> Tuple[np.ndarray, Dict[str, Any]]:
    """
    Loads raw elevation array from a local GeoTIFF (.tif/.tiff) file via rasterio or tifffile/PIL.
    Resizes to target grid_size x grid_size.
    """
    if not os.path.exists(tif_path):
        raise FileNotFoundError(f"Local GeoTIFF file not found at: {tif_path}")
        
    print(f"[DataFetcher] Loading real GeoTIFF DEM file from: {tif_path}")
    raw_data = None
    
    # Try rasterio first
    try:
        import rasterio
        with rasterio.open(tif_path) as src:
            raw_data = src.read(1).astype(np.float32)
            nodata = src.nodata
            if nodata is not None:
                raw_data[raw_data == nodata] = np.nan
    except Exception:
        pass
        
    # Try tifffile fallback
    if raw_data is None:
        try:
            import tifffile
            raw_data = tifffile.imread(tif_path).astype(np.float32)
        except Exception:
            pass
            
    # Try PIL fallback
    if raw_data is None:
        img = Image.open(tif_path)
        raw_data = np.array(img, dtype=np.float32)
        
    # Clean invalid / nodata values (< -500 or NaNs)
    invalid_mask = np.isnan(raw_data) | (raw_data < -500) | (raw_data > 9000)
    if np.all(invalid_mask):
        raise ValueError("GeoTIFF contains no valid elevation data.")
        
    valid_min = float(np.nanmin(raw_data[~invalid_mask]))
    raw_data[invalid_mask] = valid_min
    
    # Resize to grid_size x grid_size using scipy
    import scipy.ndimage
    zoom_y = grid_size / raw_data.shape[0]
    zoom_x = grid_size / raw_data.shape[1]
    dem_grid = scipy.ndimage.zoom(raw_data, (zoom_y, zoom_x))
    
    min_elev = float(np.min(dem_grid))
    max_elev = float(np.max(dem_grid))
    
    meta = {
        "min_elevation": min_elev,
        "max_elevation": max_elev,
        "source": f"Real Local GeoTIFF ({os.path.basename(tif_path)})",
        "file_path": tif_path,
        "is_synthetic": False
    }
    return dem_grid, meta

def fetch_dem_tile(
    bbox: Tuple[float, float, float, float],
    grid_size: int = 128,
    api_key: str = "",
    local_tif_path: Optional[str] = None
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """
    Fetches raw DEM elevation data for bbox.
    Priority order:
    1. local_tif_path (Loads real GeoTIFF file from disk if specified)
    2. OpenTopography API (if api_key provided)
    3. Synthetic DEM Fallback (Multi-octave procedural terrain)
    """
    # 1. Local GeoTIFF file on disk
    if local_tif_path and os.path.exists(local_tif_path):
        try:
            return load_local_geotiff_dem(local_tif_path, grid_size=grid_size)
        except Exception as e:
            print(f"[DataFetcher] Warning: Error loading local GeoTIFF ({e}), attempting fallback...")

    min_lon, min_lat, max_lon, max_lat = bbox
    
    # 2. Try OpenTopography API if key provided
    if api_key:
        try:
            url = f"https://portal.opentopography.org/API/globaldem?demtype=SRTMGL1&south={min_lat}&north={max_lat}&west={min_lon}&east={max_lon}&outputFormat=AAIGrid&API_Key={api_key}"
            print(f"[DataFetcher] Fetching real DEM via OpenTopography API...")
            resp = requests.get(url, timeout=5)
            if resp.status_code == 200:
                lines = resp.text.splitlines()
                data_lines = [l for l in lines if not l.startswith(('ncols', 'nrows', 'xllcorner', 'yllcorner', 'cellsize', 'NODATA_value'))]
                grid = np.loadtxt(data_lines)
                if grid.shape[0] > 0 and grid.shape[1] > 0:
                    import scipy.ndimage
                    zoom_y = grid_size / grid.shape[0]
                    zoom_x = grid_size / grid.shape[1]
                    grid_resized = scipy.ndimage.zoom(grid, (zoom_y, zoom_x))
                    meta = {
                        "min_elevation": float(np.min(grid_resized)),
                        "max_elevation": float(np.max(grid_resized)),
                        "source": "OpenTopography SRTMGL1 30m",
                        "is_synthetic": False
                    }
                    return grid_resized, meta
        except Exception as e:
            print(f"[DataFetcher] Warning: OpenTopography API call failed ({e}), falling back to synthetic generator.")
            
    # 3. Synthetic DEM Fallback
    print(f"[DataFetcher] Using Synthetic Multi-Octave DEM generator fallback for BBox {bbox}...")
    dem = generate_synthetic_dem(bbox, grid_size=grid_size)
    meta = {
        "min_elevation": float(np.min(dem)),
        "max_elevation": float(np.max(dem)),
        "source": "Synthetic Multi-Octave DEM (Offline Fallback)",
        "is_synthetic": True
    }
    return dem, meta

def fetch_optical_imagery(bbox: Tuple[float, float, float, float], dem: np.ndarray, img_size: int = 512) -> Image.Image:
    """
    Fetches matching optical satellite RGB image tile for bbox.
    If offline or API fails, synthesizes terrain-aware satellite imagery based on elevation & slope.
    """
    min_lon, min_lat, max_lon, max_lat = bbox
    
    # Attempt fetching satellite tile from ArcGIS World Imagery tile server
    try:
        lat_rad = math.radians((min_lat + max_lat) / 2.0)
        n = 2.0 ** 12  # Zoom level 12
        xtile = int((((min_lon + max_lon) / 2.0) + 180.0) / 360.0 * n)
        ytile = int((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n)
        
        tile_url = f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/12/{ytile}/{xtile}"
        resp = requests.get(tile_url, timeout=3, headers={"User-Agent": "TerraSat3D/1.0"})
        if resp.status_code == 200:
            from io import BytesIO
            img = Image.open(BytesIO(resp.content)).convert("RGB")
            return img.resize((img_size, img_size), Image.Resampling.LANCZOS)
    except Exception:
        pass
        
    # Synthesize realistic terrain-aware optical texture from DEM
    import scipy.ndimage
    dem_resized = scipy.ndimage.zoom(dem, (img_size / dem.shape[0], img_size / dem.shape[1]))
    
    dy, dx = np.gradient(dem_resized)
    slope = np.sqrt(dx**2 + dy**2)
    
    min_h, max_h = np.min(dem_resized), np.max(dem_resized)
    norm_h = (dem_resized - min_h) / max(1.0, (max_h - min_h))
    
    rgb = np.zeros((img_size, img_size, 3), dtype=np.uint8)
    
    rgb[:, :, 0] = (40 + norm_h * 80 + slope * 0.1).astype(np.uint8)
    rgb[:, :, 1] = (90 + (1.0 - norm_h) * 70 - slope * 0.2).astype(np.uint8)
    rgb[:, :, 2] = (30 + norm_h * 40).astype(np.uint8)
    
    rock_mask = (norm_h > 0.6) | (slope > np.percentile(slope, 75))
    rgb[rock_mask, 0] = (120 + norm_h[rock_mask] * 60).astype(np.uint8)
    rgb[rock_mask, 1] = (110 + norm_h[rock_mask] * 50).astype(np.uint8)
    rgb[rock_mask, 2] = (100 + norm_h[rock_mask] * 40).astype(np.uint8)
    
    snow_mask = norm_h > 0.82
    rgb[snow_mask] = [240, 245, 255]
    
    img = Image.fromarray(rgb)
    return img.filter(ImageFilter.SMOOTH)
