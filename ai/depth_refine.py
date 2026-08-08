import numpy as np
from PIL import Image
import scipy.ndimage
from typing import Tuple

_depth_pipeline = None

def get_depth_pipeline():
    """
    Lazy loader for HuggingFace Depth Anything V2 model.
    Falls back gracefully if transformers/torch is unavailable or downloading fails.
    """
    global _depth_pipeline
    if _depth_pipeline is not None:
        return _depth_pipeline
        
    try:
        from transformers import pipeline
        import torch
        device = 0 if torch.cuda.is_available() else -1
        # Load Depth Anything V2 small HF model
        _depth_pipeline = pipeline(
            task="depth-estimation",
            model="LiheYoung/depth-anything-small-hf",
            device=device
        )
        return _depth_pipeline
    except Exception as e:
        print(f"[DepthRefine] HuggingFace Depth Anything V2 not available, using guided-filter fallback: {e}")
        return None

def predict_monocular_depth(optical_img: Image.Image, target_shape: Tuple[int, int]) -> np.ndarray:
    """
    Runs Depth Anything V2 inference on optical satellite tile.
    Falls back to image gradient guided filter if model is offline.
    """
    pipe = get_depth_pipeline()
    if pipe is not None:
        try:
            result = pipe(optical_img)
            depth_map = np.array(result["depth"], dtype=np.float32)
            # Resize depth map to target grid size
            zoom_y = target_shape[0] / depth_map.shape[0]
            zoom_x = target_shape[1] / depth_map.shape[1]
            depth_resized = scipy.ndimage.zoom(depth_map, (zoom_y, zoom_x))
            
            # Normalize to [0, 1]
            min_d, max_d = np.min(depth_resized), np.max(depth_resized)
            if max_d > min_d:
                depth_resized = (depth_resized - min_d) / (max_d - min_d)
            return depth_resized
        except Exception as e:
            print(f"[DepthRefine] Inference error, falling back to guided filter: {e}")
            
    # Fallback: High-pass detail extraction using Sobel/Laplacian on optical grayscale
    gray = np.array(optical_img.convert("L"), dtype=np.float32)
    # Resize gray to target shape
    zoom_y = target_shape[0] / gray.shape[0]
    zoom_x = target_shape[1] / gray.shape[1]
    gray_resized = scipy.ndimage.zoom(gray, (zoom_y, zoom_x))
    
    # Sobel gradient detail map
    gy, gx = np.gradient(gray_resized)
    detail = np.sqrt(gx**2 + gy**2)
    min_d, max_d = np.min(detail), np.max(detail)
    if max_d > min_d:
        detail = (detail - min_d) / (max_d - min_d)
    return detail

def refine_elevation(dem: np.ndarray, optical_img: Image.Image, blend_factor: float = 0.15) -> np.ndarray:
    """
    Blends measured DEM elevation (anchors absolute height) with AI monocular depth details (sharpens micro-relief).
    - dem: 2D numpy array (shape: H x W)
    - optical_img: PIL Image matching bbox
    - blend_factor: relative strength of AI micro-detail enhancement (0.05 to 0.3)
    Returns refined 2D elevation grid (shape: H x W).
    """
    H, W = dem.shape
    
    # Predict relative monocular depth micro-detail map
    ai_detail = predict_monocular_depth(optical_img, target_shape=(H, W))
    
    # Smooth raw DEM slightly to isolate low-frequency macro terrain
    macro_dem = scipy.ndimage.gaussian_filter(dem, sigma=1.0)
    
    # Elevation range for scaling AI micro-detail
    elev_range = float(np.max(dem) - np.min(dem))
    if elev_range < 1.0:
        elev_range = 100.0
        
    # Micro-detail offset (zero-centered AI detail map)
    ai_detail_centered = ai_detail - np.mean(ai_detail)
    
    # Blend: Refined Height = Measured DEM + (AI_Micro_Detail * elev_range * blend_factor)
    refined_dem = macro_dem + (ai_detail_centered * elev_range * blend_factor)
    
    # Preserve absolute min/max bounds from DEM
    refined_dem = np.clip(refined_dem, np.min(dem), np.max(dem))
    return refined_dem
