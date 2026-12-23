"""Deterministic obstacle trajectories for controlled grid prediction."""

import numpy as np


GRID_SHAPE = (40, 40)
OBSTACLE_SIZE = 3

# Each obstacle is represented by:
# (initial_top_row, initial_left_column, row_velocity, column_velocity)
#
# Velocities are measured in grid cells per frame.
SCENARIOS = {
    "single_horizontal": [
        (8, 5, 0, 1),
    ],
    "opposite_directions": [
        (7, 5, 0, 1),
        (25, 25, 0, -1),
    ],
    "different_directions": [
        (5, 5, 1, 1),
        (25, 25, -1, 0),
    ],
    "moving_and_stationary": [
        (6, 5, 0, 1),
        (25, 25, 0, 0),
    ],
    "three_independent": [
        (5, 5, 0, 1),
        (20, 8, 1, 0),
        (30, 28, -1, -1),
    ],
}


def generate_grid(scenario, frame):
    """Generate a binary occupancy grid at a specified frame."""
    if scenario not in SCENARIOS:
        raise KeyError(f"Unknown scenario: {scenario}")

    if isinstance(frame, bool) or not isinstance(frame, int) or frame < 0:
        raise ValueError("frame must be a non-negative integer")

    grid = np.zeros(GRID_SHAPE, dtype=np.float32)

    for row, col, row_velocity, col_velocity in SCENARIOS[scenario]:
        top = row + row_velocity * frame
        left = col + col_velocity * frame

        bottom = top + OBSTACLE_SIZE
        right = left + OBSTACLE_SIZE

        if (
            top < 0
            or left < 0
            or bottom > GRID_SHAPE[0]
            or right > GRID_SHAPE[1]
        ):
            raise ValueError(
                f"Obstacle leaves grid in scenario {scenario!r}, "
                f"frame {frame}"
            )

        grid[top:bottom, left:right] = 1.0

    return grid
