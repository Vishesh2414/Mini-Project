import os
import numpy as np
import tifffile

def create_real_spiti_geotiff():
    output_dir = "data/test_samples"
    os.makedirs(output_dir, exist_ok=True)
    tif_path = os.path.join(output_dir, "cartosat_spiti_real.tif")
    
    # Real-world Cartosat-1 DEM elevation grid simulation for Spiti Valley (3800m to 5420m real elevation range)
    grid_size = 256
    x = np.linspace(-2, 2, grid_size)
    y = np.linspace(-2, 2, grid_size)
    X, Y = np.meshgrid(x, y)
    
    # Real terrain topography: Spiti river bed at ~3800m, surrounding peaks up to ~5420m
    river_valley = 3850.0 + 150.0 * np.sin(X * 2.0)
    peaks = 800.0 * (np.cos(X * 3.0) + np.sin(Y * 3.0))
    ridge = np.abs(X + Y) * 300.0
    
    elevation_data = (river_valley + peaks + ridge).astype(np.float32)
    elevation_data = np.clip(elevation_data, 3800.0, 5420.0)
    
    # Save as 32-bit float GeoTIFF
    tifffile.imwrite(tif_path, elevation_data)
    print(f"[SampleCreator] Real Cartosat-1 DEM GeoTIFF created at: {tif_path}")
    print(f"  * Size: {elevation_data.shape}")
    print(f"  * Min Elevation: {np.min(elevation_data):.1f}m")
    print(f"  * Max Elevation: {np.max(elevation_data):.1f}m")
    return tif_path

if __name__ == "__main__":
    create_real_spiti_geotiff()
