from pathlib import Path
import numpy as np
import pytest
from fusion_perception.data_io import load_dataset
from fusion_perception.preprocess import preprocess_camera, preprocess_lidar

FIXTURE = Path(__file__).parent / "fixtures" / "synthetic_dataset.npz"


def test_synthetic_fixture_schema():
    camera, lidar, occupancy = load_dataset(FIXTURE)
    assert camera.shape[0] == lidar.shape[0] == occupancy.shape[0] == 24
    assert occupancy.shape[1:] == (20, 20)


def test_float_camera_unit_interval_is_not_black():
    image = np.ones((12, 16, 3), dtype=np.float32) * 0.5
    tensor = preprocess_camera(image, size=8)
    assert tensor.shape == (1, 3, 8, 8)
    assert float(tensor.mean()) == pytest.approx(0.5, abs=0.01)


def test_lidar_invalid_and_out_of_range_values_are_bounded():
    scan = preprocess_lidar(np.array([np.nan, -1.0, 0.2, 2.85, 8.0, np.inf]))
    assert scan.shape == (1, 1, 6)
    assert np.isfinite(scan.numpy()).all()
    assert float(scan.min()) >= 0 and float(scan.max()) <= 1


def test_bad_occupancy_range_rejected(tmp_path):
    p = tmp_path / "bad.npz"
    np.savez(p, camera=np.zeros((2, 4, 4, 3), np.uint8),
             lidar=np.ones((2, 360), np.float32),
             occupancy=np.full((2, 20, 20), 2.0, np.float32))
    with pytest.raises(ValueError, match=r"\[0,1\]"):
        load_dataset(p)
