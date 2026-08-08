import numpy as np
from PIL import Image
from typing import Dict, Any, Tuple

# Class definitions
CLASS_FOREST = 0
CLASS_WATER = 1
CLASS_SNOW = 2
CLASS_URBAN = 3
CLASS_BARE = 4

CLASS_NAMES = {
    CLASS_FOREST: "forest",
    CLASS_WATER: "water",
    CLASS_SNOW: "snow",
    CLASS_URBAN: "urban",
    CLASS_BARE: "bare"
}

CLASS_COLORS = {
    CLASS_FOREST: (34, 139, 34),    # Forest Green
    CLASS_WATER: (30, 144, 255),    # Deep Water Blue
    CLASS_SNOW: (240, 248, 255),   # Snow White
    CLASS_URBAN: (220, 20, 60),     # Crimson / Built-up
    CLASS_BARE: (210, 180, 140)    # Tan / Bare soil & rock
}

def segment_landcover(optical_img: Image.Image, dem: np.ndarray) -> Tuple[np.ndarray, Dict[str, float], Image.Image]:
    """
    Performs landcover classification using spectral/color analysis and DEM elevation rules.
    Returns:
      - mask: 2D integer numpy array of class IDs
      - breakdown: dict of percentage breakdown per landcover type
      - color_overlay: PIL Image RGBA color mask texture
    """
    img_rgb = np.array(optical_img.convert("RGB"), dtype=np.float32)
    R, G, B = img_rgb[:, :, 0], img_rgb[:, :, 1], img_rgb[:, :, 2]
    
    # Calculate Excess Green Index (ExG) for vegetation
    total_rgb = np.maximum(1.0, R + G + B)
    exg = (2.0 * G - R - B) / total_rgb
    
    # Brightness for snow / bare / urban
    brightness = (R + G + B) / 3.0
    
    # Resize DEM to match optical image dimensions if necessary
    if dem.shape != (optical_img.height, optical_img.width):
        import scipy.ndimage
        zoom_y = optical_img.height / dem.shape[0]
        zoom_x = optical_img.width / dem.shape[1]
        dem_match = scipy.ndimage.zoom(dem, (zoom_y, zoom_x))
    else:
        dem_match = dem
        
    H, W = optical_img.height, optical_img.width
    mask = np.full((H, W), CLASS_BARE, dtype=np.int32)
    
    # Rule 1: Water (High Blue vs Red, low brightness)
    water_mask = (B > R * 1.1) & (B > G * 0.95) & (brightness < 160)
    mask[water_mask] = CLASS_WATER
    
    # Rule 2: Vegetation / Forest (ExG > 0.05 and G > R)
    forest_mask = (exg > 0.04) & (G > R) & (~water_mask)
    mask[forest_mask] = CLASS_FOREST
    
    # Rule 3: Snow / Ice (High brightness > 210 and high elevation > 70th percentile)
    snow_thresh = np.percentile(dem_match, 70) if np.max(dem_match) > 1500 else 8000
    snow_mask = (brightness > 205) & (dem_match > snow_thresh) & (~water_mask)
    mask[snow_mask] = CLASS_SNOW
    
    # Rule 4: Urban / Built-up (High Red-to-Green ratio with moderate brightness)
    urban_mask = (R > G * 1.15) & (brightness > 100) & (brightness < 210) & (~forest_mask) & (~water_mask) & (~snow_mask)
    mask[urban_mask] = CLASS_URBAN
    
    # Compute statistical breakdown (%)
    total_pixels = float(H * W)
    breakdown = {}
    for class_id, class_name in CLASS_NAMES.items():
        count = float(np.sum(mask == class_id))
        breakdown[class_name] = round((count / total_pixels) * 100.0, 2)
        
    # Generate RGBA color overlay image
    overlay_rgb = np.zeros((H, W, 4), dtype=np.uint8)
    for class_id, color in CLASS_COLORS.items():
        c_mask = (mask == class_id)
        overlay_rgb[c_mask, 0] = color[0]
        overlay_rgb[c_mask, 1] = color[1]
        overlay_rgb[c_mask, 2] = color[2]
        overlay_rgb[c_mask, 3] = 180  # Semi-transparent alpha
        
    color_overlay = Image.fromarray(overlay_rgb, mode="RGBA")
    return mask, breakdown, color_overlay
