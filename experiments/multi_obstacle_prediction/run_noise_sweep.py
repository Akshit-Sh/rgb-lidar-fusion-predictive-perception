"""Repeated-seed evaluation of occupancy-grid prediction under noise."""

import csv
import json
import platform
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import scipy

from fusion_perception.prediction import (
    ConstantVelocityGridPredictor,
    MultiObstacleGridPredictor,
)

from robustness_scenarios import generate_case
from run_robustness import calculate_metrics


ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = ROOT / "results" / "multi_obstacle_prediction" / "noise_sweep"

SEEDS = range(30)
BASE_SEED = 20270000
HORIZONS = (1, 2)
THRESHOLD = 0.5


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    predictors = {
        "stationary": None,
        "global_centroid": ConstantVelocityGridPredictor(),
        "multi_obstacle": MultiObstacleGridPredictor(
            threshold=THRESHOLD,
            max_match_distance=5.0,
        ),
    }

    rows = []

    for seed_index in SEEDS:
        previous_seed = BASE_SEED + 2 * seed_index
        current_seed = previous_seed + 1

        previous, current, future = generate_case(
            "noisy_observations",
            previous_seed=previous_seed,
            current_seed=current_seed,
        )

        for horizon in HORIZONS:
            ground_truth = future[horizon]

            for name, predictor in predictors.items():
                if predictor is None:
                    prediction = current.copy()
                else:
                    prediction = predictor.predict(
                        previous,
                        current,
                        steps=horizon,
                    )

                metrics = calculate_metrics(prediction, ground_truth)

                rows.append({
                    "seed_index": seed_index,
                    "previous_seed": previous_seed,
                    "current_seed": current_seed,
                    "predictor": name,
                    "horizon_frames": horizon,
                    **metrics,
                })

    fields = [
        "seed_index",
        "previous_seed",
        "current_seed",
        "predictor",
        "horizon_frames",
        "iou",
        "precision",
        "recall",
        "f1",
        "mae",
        "tp",
        "fp",
        "fn",
    ]

    with (OUTPUT_DIR / "metrics_by_seed.csv").open(
        "w", newline="", encoding="utf-8"
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    grouped = defaultdict(list)

    for row in rows:
        grouped[(row["predictor"], row["horizon_frames"])].append(row)

    summary = []

    for (name, horizon), selected in sorted(grouped.items()):
        result = {
            "predictor": name,
            "horizon_frames": horizon,
            "seed_count": len(selected),
        }

        for metric in ("iou", "precision", "recall", "f1", "mae"):
            values = np.array(
                [row[metric] for row in selected],
                dtype=np.float64,
            )
            result[f"{metric}_mean"] = float(np.mean(values))
            result[f"{metric}_std"] = float(np.std(values, ddof=1))

        summary.append(result)

    summary_fields = [
        "predictor",
        "horizon_frames",
        "seed_count",
        "iou_mean", "iou_std",
        "precision_mean", "precision_std",
        "recall_mean", "recall_std",
        "f1_mean", "f1_std",
        "mae_mean", "mae_std",
    ]

    with (OUTPUT_DIR / "metrics_summary.csv").open(
        "w", newline="", encoding="utf-8"
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=summary_fields)
        writer.writeheader()
        writer.writerows(summary)

    metadata = {
        "experiment": "repeated_seed_noise_robustness",
        "status": "synthetic_algorithm_stress_evaluation",
        "scenario": "noisy_observations",
        "seed_count": len(SEEDS),
        "base_seed": BASE_SEED,
        "seed_policy": (
            "Previous and current observations use distinct "
            "deterministic seeds for each realization."
        ),
        "grid_shape": [40, 40],
        "obstacle_size_cells": [3, 3],
        "occupied_cell_dropout_probability": 0.10,
        "empty_cell_false_positive_probability": 0.005,
        "forecast_horizons": list(HORIZONS),
        "predictors": list(predictors),
        "aggregation": "Mean and sample standard deviation across seeds.",
        "standard_deviation": "Sample standard deviation, ddof=1.",
        "ground_truth": "Clean procedural future occupancy grids.",
        "python_version": sys.version,
        "platform": platform.platform(),
        "numpy_version": np.__version__,
        "scipy_version": scipy.__version__,
        "limitations": [
            "One fixed obstacle-motion configuration.",
            "Procedurally generated observations, not real sensor data.",
            "One noise model and fixed noise probabilities.",
            "No Gazebo or physical robot validation.",
            "No learned temporal predictor is evaluated.",
        ],
    }

    with (OUTPUT_DIR / "experiment_metadata.json").open(
        "w", encoding="utf-8"
    ) as handle:
        json.dump(metadata, handle, indent=2)

    print(f"Noise realizations: {len(SEEDS)}")
    print(f"Predictors: {len(predictors)}")
    print(f"Horizons: {list(HORIZONS)}")
    print(f"Individual evaluations: {len(rows)}")
    print(f"Results directory: {OUTPUT_DIR}")
    print("\nMean +/- sample standard deviation:")

    for row in summary:
        print(
            f"{row['predictor']:16s} "
            f"horizon={row['horizon_frames']} "
            f"IoU={row['iou_mean']:.4f} +/- {row['iou_std']:.4f} "
            f"F1={row['f1_mean']:.4f} +/- {row['f1_std']:.4f} "
            f"MAE={row['mae_mean']:.5f} +/- {row['mae_std']:.5f}"
        )


if __name__ == "__main__":
    main()
