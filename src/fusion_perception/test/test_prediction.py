import numpy as np
import pytest

from fusion_perception.prediction import ConstantVelocityGridPredictor


def test_stationary_grid():
    grid = np.zeros((20, 20), dtype=np.float32)
    grid[5:8, 5:8] = 1.0

    result = ConstantVelocityGridPredictor().predict(grid, grid)

    np.testing.assert_array_equal(result, grid)


def test_horizontal_motion():
    previous = np.zeros((20, 20), dtype=np.float32)
    current = np.zeros((20, 20), dtype=np.float32)

    previous[5:8, 3:6] = 1.0
    current[5:8, 4:7] = 1.0

    expected = np.zeros((20, 20), dtype=np.float32)
    expected[5:8, 5:8] = 1.0

    result = ConstantVelocityGridPredictor().predict(previous, current)

    np.testing.assert_array_equal(result, expected)


def test_vertical_motion():
    previous = np.zeros((20, 20), dtype=np.float32)
    current = np.zeros((20, 20), dtype=np.float32)

    previous[3:6, 5:8] = 1.0
    current[4:7, 5:8] = 1.0

    expected = np.zeros((20, 20), dtype=np.float32)
    expected[5:8, 5:8] = 1.0

    result = ConstantVelocityGridPredictor().predict(previous, current)

    np.testing.assert_array_equal(result, expected)


def test_two_step_prediction():
    previous = np.zeros((20, 20), dtype=np.float32)
    current = np.zeros((20, 20), dtype=np.float32)

    previous[5:8, 3:6] = 1.0
    current[5:8, 4:7] = 1.0

    expected = np.zeros((20, 20), dtype=np.float32)
    expected[5:8, 6:9] = 1.0

    result = ConstantVelocityGridPredictor().predict(
        previous, current, steps=2
    )

    np.testing.assert_array_equal(result, expected)


def test_empty_previous_grid_returns_current():
    previous = np.zeros((20, 20), dtype=np.float32)
    current = np.zeros((20, 20), dtype=np.float32)
    current[5:8, 5:8] = 1.0

    result = ConstantVelocityGridPredictor().predict(previous, current)

    np.testing.assert_array_equal(result, current)


def test_empty_current_grid_returns_current():
    previous = np.zeros((20, 20), dtype=np.float32)
    current = np.zeros((20, 20), dtype=np.float32)
    previous[5:8, 5:8] = 1.0

    result = ConstantVelocityGridPredictor().predict(previous, current)

    np.testing.assert_array_equal(result, current)


def test_different_shapes_raise_error():
    previous = np.zeros((20, 20), dtype=np.float32)
    current = np.zeros((10, 10), dtype=np.float32)

    with pytest.raises(ValueError):
        ConstantVelocityGridPredictor().predict(previous, current)


def test_non_2d_input_raises_error():
    previous = np.zeros((20, 20), dtype=np.float32)
    current = np.zeros(400, dtype=np.float32)

    with pytest.raises(ValueError):
        ConstantVelocityGridPredictor().predict(previous, current)
