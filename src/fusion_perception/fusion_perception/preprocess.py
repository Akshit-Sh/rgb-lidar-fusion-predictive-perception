import numpy as np
import torch


def preprocess_camera(rgb, size=256):
    """Convert one RGB HxWx3 image to a 1x3xSxS float tensor in [0, 1].

    uint8 inputs are interpreted as [0,255]; floating inputs in [0,1] are
    preserved, while floating inputs outside that range are interpreted as
    [0,255] and clipped. The input is RGB (not BGR).
    """
    import cv2

    a = np.asarray(rgb)
    if a.ndim != 3 or a.shape[2] != 3 or a.shape[0] == 0 or a.shape[1] == 0:
        raise ValueError(f"Expected non-empty HxWx3 RGB image, got {a.shape}")
    if np.issubdtype(a.dtype, np.floating):
        a = np.nan_to_num(a, nan=0.0, posinf=255.0, neginf=0.0)
        if a.size and float(a.max()) <= 1.0 and float(a.min()) >= 0.0:
            a = np.clip(a, 0.0, 1.0) * 255.0
        a = np.clip(a, 0.0, 255.0).astype(np.uint8)
    else:
        a = np.clip(a, 0, 255).astype(np.uint8)
    a = cv2.resize(a, (int(size), int(size)), interpolation=cv2.INTER_AREA)
    a = np.ascontiguousarray(a.astype(np.float32) / 255.0)
    return torch.from_numpy(a).permute(2, 0, 1).unsqueeze(0)


def preprocess_lidar(ranges, min_range=0.20, max_range=5.50):
    """Convert a 1-D range scan to a 1x1xR float tensor in [0, 1]."""
    if not 0 < min_range < max_range:
        raise ValueError("Invalid LiDAR range bounds")
    x = np.asarray(ranges, dtype=np.float32)
    if x.ndim != 1 or x.size == 0:
        raise ValueError("LiDAR ranges must be non-empty 1-D")
    x = np.nan_to_num(x, nan=max_range, posinf=max_range, neginf=min_range)
    x = np.clip(x, min_range, max_range)
    return torch.from_numpy(((x - min_range) / (max_range - min_range)).copy()).view(1, 1, -1)
