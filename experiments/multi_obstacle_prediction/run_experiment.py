"""Controlled evaluation of classical occupancy-grid predictors."""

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

from scenarios import SCENARIOS, generate_grid


ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = ROOT / "results" / "multi_obstacle_prediction"

THRESHOLD = 0.5
HORIZONS = (1, 2)


def calculate_metrics(prediction, ground_truth):
    """Calculate binary occupancy metrics and full-grid MAE."""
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
        if precision + recall
        else 0.0
    )

    mae = float(np.mean(np.abs(prediction - ground_truth)))

    return {
        "iou": iou,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "mae": mae,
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


def write_csv(path, rows, fieldnames):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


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

    for scenario in SCENARIOS:
        previous = generate_grid(scenario, 0)
        current = generate_grid(scenario, 1)

        for horizon in HORIZONS:
            ground_truth = generate_grid(scenario, 1 + horizon)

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
        "scenario",
        "predictor",
        "horizon_frames",
        "grid_height",
        "grid_width",
        "iou",
        "precision",
        "recall",
        "f1",
        "mae",
        "tp",
        "fp",
        "fn",
    ]

    write_csv(
        OUTPUT_DIR / "metrics_by_scenario.csv",
        rows,
        fields,
    )

    summary_rows = []

    for predictor_name in predictors:
        for horizon in HORIZONS:
            selected = [
                row for row in rows
                if row["predictor"] == predictor_name
                and row["horizon_frames"] == horizon
            ]

            summary_rows.append({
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
        "predictor",
        "horizon_frames",
        "scenario_count",
        "iou",
        "precision",
        "recall",
        "f1",
        "mae",
    ]

    write_csv(
        OUTPUT_DIR / "metrics_summary.csv",
        summary_rows,
        summary_fields,
    )

    metadata = {
        "experiment": "controlled_multi_obstacle_grid_prediction",
        "status": "synthetic_algorithm_validation",
        "grid_shape": [40, 40],
        "obstacle_size_cells": [3, 3],
        "observed_frames": [0, 1],
        "forecast_horizons": list(HORIZONS),
        "occupancy_threshold": THRESHOLD,
        "multi_obstacle_max_match_distance_cells": 5.0,
        "scenarios": list(SCENARIOS),
        "predictors": list(predictors),
        "metrics": [
            "IoU",
            "precision",
            "recall",
            "F1",
            "full_grid_MAE",
        ],
        "empty_metric_convention": (
            "Precision, recall, IoU and F1 are zero when their "
            "denominators are zero."
        ),
        "aggregation": (
            "Unweighted arithmetic mean across scenarios for each "
            "predictor and forecast horizon."
        ),
        "random_seed": None,
        "python_version": sys.version,
        "platform": platform.platform(),
        "numpy_version": np.__version__,
        "scipy_version": scipy.__version__,
        "git_commit": get_git_commit(),
        "limitations": [
            "Procedurally generated ground-truth occupancy grids.",
            "Perfect obstacle observations; no sensor noise or occlusion.",
            "Constant-velocity trajectories only.",
            "No Gazebo or physical robot validation.",
            "No learned temporal predictor is evaluated.",
        ],
    }

    with (OUTPUT_DIR / "experiment_metadata.json").open(
        "w", encoding="utf-8"
    ) as handle:
        json.dump(metadata, handle, indent=2)

    print(f"Scenarios evaluated: {len(SCENARIOS)}")
    print(f"Predictors evaluated: {len(predictors)}")
    print(f"Forecast horizons: {list(HORIZONS)}")
    print(f"Individual evaluations: {len(rows)}")
    print(f"Results directory: {OUTPUT_DIR}")
    print("\nMacro-averaged results:")

    for row in summary_rows:
        print(
            f"{row['predictor']:16s} "
            f"horizon={row['horizon_frames']} "
            f"IoU={row['iou']:.4f} "
            f"F1={row['f1']:.4f} "
            f"MAE={row['mae']:.5f}"
        )


if __name__ == "__main__":
    main()
