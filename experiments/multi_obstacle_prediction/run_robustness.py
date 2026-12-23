"""Evaluate classical predictors under controlled stress scenarios."""

import csv
import json
import platform
import subprocess
import sys
from pathlib import Path

import numpy as np
import scipy

from fusion_perception.prediction import (
    ConstantVelocityGridPredictor,
    MultiObstacleGridPredictor,
)

from robustness_scenarios import TRAJECTORIES, generate_case


ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = ROOT / "results" / "multi_obstacle_prediction" / "robustness"

THRESHOLD = 0.5
HORIZONS = (1, 2)


def calculate_metrics(prediction, ground_truth):
    prediction = np.asarray(prediction, dtype=np.float32)
    ground_truth = np.asarray(ground_truth, dtype=np.float32)

    if prediction.shape != ground_truth.shape:
        raise ValueError("Prediction and ground truth shapes differ")

    pred_binary = prediction >= THRESHOLD
    true_binary = ground_truth >= THRESHOLD

    tp = int(np.logical_and(pred_binary, true_binary).sum())
    fp = int(np.logical_and(pred_binary, ~true_binary).sum())
    fn = int(np.logical_and(~pred_binary, true_binary).sum())

    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    iou = tp / (tp + fp + fn) if tp + fp + fn else 0.0

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0.0
    )

    return {
        "iou": iou,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "mae": float(np.mean(np.abs(prediction - ground_truth))),
        "tp": tp,
        "fp": fp,
        "fn": fn,
    }


def get_git_commit():
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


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

    for scenario in TRAJECTORIES:
        previous, current, future = generate_case(scenario)

        for horizon in HORIZONS:
            ground_truth = future[horizon]

            for predictor_name, predictor in predictors.items():
                if predictor_name == "stationary":
                    prediction = current.copy()
                else:
                    prediction = predictor.predict(
                        previous,
                        current,
                        steps=horizon,
                    )

                metrics = calculate_metrics(prediction, ground_truth)

                rows.append({
                    "scenario": scenario,
                    "predictor": predictor_name,
                    "horizon_frames": horizon,
                    "grid_height": current.shape[0],
                    "grid_width": current.shape[1],
                    **metrics,
                })

    fields = [
        "scenario", "predictor", "horizon_frames",
        "grid_height", "grid_width",
        "iou", "precision", "recall", "f1", "mae",
        "tp", "fp", "fn",
    ]

    with (OUTPUT_DIR / "metrics_by_scenario.csv").open(
        "w", newline="", encoding="utf-8"
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    summary = []

    for predictor_name in predictors:
        for horizon in HORIZONS:
            selected = [
                row for row in rows
                if row["predictor"] == predictor_name
                and row["horizon_frames"] == horizon
            ]

            summary.append({
                "predictor": predictor_name,
                "horizon_frames": horizon,
                "scenario_count": len(selected),
                **{
                    metric: float(np.mean([
                        row[metric] for row in selected
                    ]))
                    for metric in ("iou", "precision", "recall", "f1", "mae")
                },
            })

    summary_fields = [
        "predictor", "horizon_frames", "scenario_count",
        "iou", "precision", "recall", "f1", "mae",
    ]

    with (OUTPUT_DIR / "metrics_summary.csv").open(
        "w", newline="", encoding="utf-8"
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=summary_fields)
        writer.writeheader()
        writer.writerows(summary)

    metadata = {
        "experiment": "multi_obstacle_prediction_robustness",
        "status": "synthetic_algorithm_stress_evaluation",
        "scenarios": list(TRAJECTORIES),
        "predictors": list(predictors),
        "grid_shape": [40, 40],
        "obstacle_size_cells": [3, 3],
        "forecast_horizons": list(HORIZONS),
        "occupancy_threshold": THRESHOLD,
        "multi_obstacle_max_match_distance_cells": 5.0,
        "noise": {
            "occupied_cell_dropout_probability": 0.10,
            "empty_cell_false_positive_probability": 0.005,
            "previous_observation_seed": 20261223,
            "current_observation_seed": 20261224,
        },
        "aggregation": (
            "Unweighted arithmetic mean across four stress scenarios."
        ),
        "python_version": sys.version,
        "platform": platform.platform(),
        "numpy_version": np.__version__,
        "scipy_version": scipy.__version__,
        "git_commit": get_git_commit(),
        "limitations": [
            "Procedurally generated synthetic occupancy grids.",
            "No real sensor data or Gazebo ground truth.",
            "Only one deterministic realization per scenario.",
            "Crossing scenario includes obstacle overlap.",
            "No learned temporal predictor is evaluated.",
        ],
    }

    with (OUTPUT_DIR / "experiment_metadata.json").open(
        "w", encoding="utf-8"
    ) as handle:
        json.dump(metadata, handle, indent=2)

    print(f"Scenarios evaluated: {len(TRAJECTORIES)}")
    print(f"Predictors evaluated: {len(predictors)}")
    print(f"Forecast horizons: {list(HORIZONS)}")
    print(f"Individual evaluations: {len(rows)}")
    print(f"Results directory: {OUTPUT_DIR}")
    print("\nMacro-averaged robustness results:")

    for row in summary:
        print(
            f"{row['predictor']:16s} "
            f"horizon={row['horizon_frames']} "
            f"IoU={row['iou']:.4f} "
            f"F1={row['f1']:.4f} "
            f"MAE={row['mae']:.5f}"
        )


if __name__ == "__main__":
    main()
