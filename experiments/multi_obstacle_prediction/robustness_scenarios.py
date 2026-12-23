"""Deterministic stress scenarios for occupancy-grid prediction."""

import numpy as np

GRID_SHAPE = (40, 40)
OBSTACLE_SIZE = 3

# (initial row, initial column, row velocity, column velocity)
TRAJECTORIES = {
    "merging": [
        (12, 6, 0, 2),
        (12, 13, 0, -2),
    ],
    "crossing": [
        (5, 5, 0, 3),
        (5, 17, 0, -3),
    ],
    "missed_detection": [
        (5, 5, 0, 1),
        (25, 25, 0, -1),
    ],
    "noisy_observations": [
        (7, 5, 0, 1),
        (25, 25, 0, -1),
    ],
}


def generate_clean_grid(scenario, frame, obstacle_indices=None):
    """Generate the clean ground-truth occupancy grid."""
    if scenario not in TRAJECTORIES:
        raise KeyError(f"Unknown scenario: {scenario}")

    if isinstance(frame, bool) or not isinstance(frame, int) or frame < 0:
        raise ValueError("frame must be a non-negative integer")

    trajectories = TRAJECTORIES[scenario]

    if obstacle_indices is None:
        obstacle_indices = range(len(trajectories))

    grid = np.zeros(GRID_SHAPE, dtype=np.float32)

    for index in obstacle_indices:
        row, col, row_velocity, col_velocity = trajectories[index]

        top = row + row_velocity * frame
        left = col + col_velocity * frame
        bottom = top + OBSTACLE_SIZE
        right = left + OBSTACLE_SIZE

        if (
            top < 0 or left < 0
            or bottom > GRID_SHAPE[0]
            or right > GRID_SHAPE[1]
        ):
            raise ValueError(
                f"Obstacle leaves grid in {scenario!r}, frame {frame}"
            )

        grid[top:bottom, left:right] = 1.0

    return grid


def add_observation_noise(grid, seed):
    """Apply deterministic cell dropout and false-positive noise."""
    rng = np.random.default_rng(seed)
    observed = grid.copy()

    occupied = grid >= 0.5
    empty = ~occupied

    dropped = rng.random(grid.shape) < 0.10
    false_positive = rng.random(grid.shape) < 0.005

    observed[occupied & dropped] = 0.0
    observed[empty & false_positive] = 1.0

    return observed


def generate_case(
    scenario,
    previous_seed=20261223,
    current_seed=20261224,
):
    """Return observations and future clean ground truth grids."""
    if scenario not in TRAJECTORIES:
        raise KeyError(f"Unknown scenario: {scenario}")

    previous = generate_clean_grid(scenario, 0)
    current = generate_clean_grid(scenario, 1)

    if scenario == "missed_detection":
        # The second obstacle is missing from the current observation only.
        current = generate_clean_grid(
            scenario, 1, obstacle_indices=[0]
        )

    elif scenario == "noisy_observations":
        previous = add_observation_noise(previous, seed=previous_seed)
        current = add_observation_noise(current, seed=current_seed)

    future = {
        1: generate_clean_grid(scenario, 2),
        2: generate_clean_grid(scenario, 3),
    }

    return previous, current, future
