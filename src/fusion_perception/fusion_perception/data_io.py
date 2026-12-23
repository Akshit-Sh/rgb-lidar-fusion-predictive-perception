from pathlib import Path
import numpy as np


def load_dataset(path):
    """Load a paired NPZ dataset with camera, lidar and occupancy arrays.

    Shapes: camera=(N,H,W,3), lidar=(N,R), occupancy=(N,20,20).
    Uses allow_pickle=False and validates finite/range constraints for labels.
    Invalid LiDAR returns may be NaN/Inf and are handled by preprocessing.
    """
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(p)
    with np.load(p, allow_pickle=False) as d:
        required = {"camera", "lidar", "occupancy"}
        missing = required - set(d.files)
        if missing:
            raise ValueError(f"Missing arrays: {sorted(missing)}")
        camera, lidar, occ = d["camera"], d["lidar"], d["occupancy"]
    if camera.ndim != 4 or camera.shape[-1] != 3 or min(camera.shape[1:3]) < 1:
        raise ValueError("camera must be NxHxWx3 with non-empty image dimensions")
    n = camera.shape[0]
    if n == 0 or lidar.ndim != 2 or lidar.shape[0] != n or lidar.shape[1] == 0:
        raise ValueError("lidar must be NxR with the same non-zero sample count")
    if occ.shape != (n, 20, 20):
        raise ValueError("occupancy must be Nx20x20 with the same sample count")
    if not np.issubdtype(camera.dtype, np.number) or not np.issubdtype(lidar.dtype, np.number):
        raise ValueError("camera and lidar arrays must be numeric")
    if not np.issubdtype(occ.dtype, np.number) or not np.isfinite(occ).all():
        raise ValueError("occupancy labels must be finite numeric values")
    if occ.min() < 0 or occ.max() > 1:
        raise ValueError("occupancy labels must lie in [0,1]")
    if np.issubdtype(camera.dtype, np.floating):
        finite_camera = camera[np.isfinite(camera)]
        if finite_camera.size and (finite_camera.min() < 0 or finite_camera.max() > 255):
            raise ValueError("floating camera values must lie in [0,255]")
    return camera, lidar, occ.astype(np.float32, copy=False)
