import numpy as np
from scipy.ndimage import label


class ConstantVelocityGridPredictor:
    """Transparent grid-centroid motion baseline; not a learned temporal network."""

    def predict(self, previous, current, steps=1):
        a = np.asarray(previous, dtype=np.float32)
        b = np.asarray(current, dtype=np.float32)

        if a.shape != b.shape or a.ndim != 2:
            raise ValueError("Expected equal 2-D grids")

        def centroid(x):
            y, xs = np.where(x >= 0.5)
            return (
                np.array([xs.mean(), y.mean()])
                if len(xs)
                else np.array([np.nan, np.nan])
            )

        c0, c1 = centroid(a), centroid(b)

        if np.isnan(c0).any() or np.isnan(c1).any():
            return b.copy()

        dx, dy = (c1 - c0) * int(steps)
        yy, xx = np.indices(b.shape)
        sx = np.rint(xx - dx).astype(int)
        sy = np.rint(yy - dy).astype(int)

        valid = (
            (sx >= 0) & (sx < b.shape[1])
            & (sy >= 0) & (sy < b.shape[0])
        )

        out = np.zeros_like(b)
        out[valid] = b[sy[valid], sx[valid]]
        return out


class MultiObstacleGridPredictor:
    """
    Classical multi-obstacle motion baseline.

    Detects connected components, associates components between two
    grids using greedy nearest-centroid matching, and projects each
    current component independently.

    This is not a learned tracker or a production multi-object tracker.
    """

    def __init__(self, threshold=0.5, max_match_distance=5.0):
        if not np.isfinite(threshold):
            raise ValueError("threshold must be finite")
        if not np.isfinite(max_match_distance) or max_match_distance <= 0:
            raise ValueError("max_match_distance must be positive and finite")

        self.threshold = float(threshold)
        self.max_match_distance = float(max_match_distance)

    def predict(self, previous, current, steps=1):
        previous = np.asarray(previous, dtype=np.float32)
        current = np.asarray(current, dtype=np.float32)

        if (
            previous.ndim != 2
            or current.ndim != 2
            or previous.shape != current.shape
        ):
            raise ValueError("Expected equal 2-D grids")

        if (
            isinstance(steps, bool)
            or not isinstance(steps, (int, np.integer))
            or steps < 1
        ):
            raise ValueError("steps must be a positive integer")

        previous_labels, previous_count = label(
            previous >= self.threshold
        )
        current_labels, current_count = label(
            current >= self.threshold
        )

        # Store each component's pixel coordinates and centroid [x, y].
        def components(labels, count):
            result = []

            for component_id in range(1, count + 1):
                ys, xs = np.where(labels == component_id)

                if len(xs) == 0:
                    continue

                centroid = np.array(
                    [xs.mean(), ys.mean()],
                    dtype=np.float32
                )
                result.append((ys, xs, centroid))

            return result

        previous_components = components(
            previous_labels, previous_count
        )
        current_components = components(
            current_labels, current_count
        )

        # Start with the current grid. Unmatched components remain here.
        output = np.zeros_like(current)

        if not current_components:
            return output

        if not previous_components:
            return current.copy()

        # Build candidate matches within the distance gate.
        candidates = []

        for prev_index, prev_component in enumerate(previous_components):
            prev_center = prev_component[2]

            for curr_index, curr_component in enumerate(current_components):
                curr_center = curr_component[2]
                distance = float(np.linalg.norm(curr_center - prev_center))

                if distance <= self.max_match_distance:
                    candidates.append(
                        (distance, prev_index, curr_index)
                    )

        # Greedy one-to-one matching: shortest candidate first.
        candidates.sort(key=lambda item: item[0])

        matches = {}
        used_previous = set()
        used_current = set()

        for _, prev_index, curr_index in candidates:
            if (
                prev_index not in used_previous
                and curr_index not in used_current
            ):
                matches[curr_index] = prev_index
                used_previous.add(prev_index)
                used_current.add(curr_index)

        # Project each current component using its own estimated motion.
        height, width = current.shape

        for curr_index, (ys, xs, curr_center) in enumerate(
            current_components
        ):
            dx = 0.0
            dy = 0.0

            if curr_index in matches:
                prev_index = matches[curr_index]
                prev_center = previous_components[prev_index][2]
                displacement = curr_center - prev_center

                dx, dy = displacement * steps

            shifted_xs = np.rint(xs + dx).astype(int)
            shifted_ys = np.rint(ys + dy).astype(int)

            valid = (
                (shifted_xs >= 0) & (shifted_xs < width)
                & (shifted_ys >= 0) & (shifted_ys < height)
            )

            values = current[ys[valid], xs[valid]]
            np.maximum.at(
                output,
                (shifted_ys[valid], shifted_xs[valid]),
                values
            )

        return output
