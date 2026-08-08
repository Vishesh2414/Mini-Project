import numpy as np
import trimesh
from PIL import Image
from typing import Dict, Any, Optional

def build_3d_mesh(
    heightmap: np.ndarray,
    metric_bounds: Dict[str, float],
    texture_img: Image.Image,
    output_path: str,
    elevation_exaggeration: float = 1.0
) -> Dict[str, Any]:
    """
    Builds a 3D textured terrain mesh from heightmap grid and exports as .glb.
    - heightmap: 2D numpy array (H x W) containing elevation values in meters.
    - metric_bounds: dict containing 'width_m' and 'height_m'.
    - texture_img: PIL Image texture.
    - output_path: file path to save output .glb mesh.
    - elevation_exaggeration: vertical scaling multiplier (default 1.0).
    """
    H, W = heightmap.shape
    width_m = metric_bounds.get("width_m", 1000.0)
    height_m = metric_bounds.get("height_m", 1000.0)
    
    # 1. Create grid coordinates X, Y in meters
    x_coords = np.linspace(-width_m / 2.0, width_m / 2.0, W)
    y_coords = np.linspace(height_m / 2.0, -height_m / 2.0, H)  # Top to bottom for image UV alignment
    X, Y = np.meshgrid(x_coords, y_coords)
    
    # Z elevation scaled with exaggeration
    Z = heightmap * elevation_exaggeration
    
    # Flatten vertices array (N_verts, 3)
    vertices = np.column_stack((X.ravel(), Z.ravel(), Y.ravel()))
    
    # 2. Compute UV coordinates (N_verts, 2)
    u_coords = np.linspace(0.0, 1.0, W)
    v_coords = np.linspace(0.0, 1.0, H)  # Top-down UV mapping
    U, V = np.meshgrid(u_coords, v_coords)
    uvs = np.column_stack((U.ravel(), V.ravel()))
    
    # 3. Generate Triangulated Faces (N_faces, 3)
    faces = []
    for r in range(H - 1):
        for c in range(W - 1):
            top_left = r * W + c
            top_right = top_left + 1
            bottom_left = (r + 1) * W + c
            bottom_right = bottom_left + 1
            
            # Triangle 1
            faces.append([top_left, bottom_left, top_right])
            # Triangle 2
            faces.append([top_right, bottom_left, bottom_right])
            
    faces = np.array(faces, dtype=np.int32)
    
    # 4. Construct Trimesh object with texture
    material = trimesh.visual.texture.SimpleMaterial(image=texture_img.convert("RGB"))
    visuals = trimesh.visual.TextureVisuals(uv=uvs, image=texture_img.convert("RGB"), material=material)
    
    mesh = trimesh.Trimesh(vertices=vertices, faces=faces, visual=visuals, process=False)
    
    # 5. Export as GLB (glTF binary)
    glb_data = mesh.export(file_type="glb")
    with open(output_path, "wb") as f:
        f.write(glb_data)
        
    bounds = mesh.bounds
    return {
        "output_path": output_path,
        "num_vertices": int(len(vertices)),
        "num_faces": int(len(faces)),
        "bbox_min": bounds[0].tolist(),
        "bbox_max": bounds[1].tolist(),
        "elevation_min": float(np.min(heightmap)),
        "elevation_max": float(np.max(heightmap))
    }
