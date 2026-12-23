"""Paired bootstrap comparisons across noise realizations."""

import csv
from pathlib import Path

import numpy as np


BASE = Path("results/multi_obstacle_prediction/noise_sweep")
INPUT = BASE / "metrics_by_seed.csv"
OUTPUT = BASE / "paired_bootstrap_comparisons.csv"

BOOTSTRAP_SAMPLES = 10000
RANDOM_SEED = 20261225

with INPUT.open(newline="", encoding="utf-8") as handle:
    rows = list(csv.DictReader(handle))

rng = np.random.default_rng(RANDOM_SEED)
results = []

for horizon in (1, 2):
    selected = [
        row for row in rows
        if int(row["horizon_frames"]) == horizon
    ]

    grouped = {}

    for row in selected:
        grouped.setdefault(row["predictor"], {})[
            int(row["seed_index"])
        ] = row

    for baseline in ("stationary", "global_centroid"):
        common_seeds = sorted(
            set(grouped["multi_obstacle"])
            & set(grouped[baseline])
        )

        if not common_seeds:
            raise ValueError(
                f"No paired seeds for horizon {horizon}, {baseline}"
            )

        for metric in ("iou", "f1", "mae"):
            multi = np.array([
                float(grouped["multi_obstacle"][seed][metric])
                for seed in common_seeds
            ])

            base = np.array([
                float(grouped[baseline][seed][metric])
                for seed in common_seeds
            ])

            differences = multi - base
            observed_mean = float(np.mean(differences))

            bootstrap_means = np.empty(BOOTSTRAP_SAMPLES)

            for i in range(BOOTSTRAP_SAMPLES):
                indices = rng.integers(
                    0, len(differences), size=len(differences)
                )
                bootstrap_means[i] = np.mean(differences[indices])

            lower, upper = np.percentile(
                bootstrap_means, [2.5, 97.5]
            )

            results.append({
                "horizon_frames": horizon,
                "comparison": f"multi_obstacle_vs_{baseline}",
                "metric": metric,
                "mean_difference": observed_mean,
                "ci_95_lower": float(lower),
                "ci_95_upper": float(upper),
                "paired_seed_count": len(common_seeds),
                "bootstrap_samples": BOOTSTRAP_SAMPLES,
                "bootstrap_random_seed": RANDOM_SEED,
            })

            print(
                f"Horizon {horizon} | {baseline} | {metric.upper()}: "
                f"difference={observed_mean:+.5f}, "
                f"95% CI=[{lower:+.5f}, {upper:+.5f}]"
            )

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
    writer = csv.DictWriter(
        handle,
        fieldnames=list(results[0].keys()),
    )
    writer.writeheader()
    writer.writerows(results)

print(f"\nSaved {len(results)} comparisons to {OUTPUT}")
print("Positive differences favour multi-obstacle for IoU/F1.")
print("Negative differences favour multi-obstacle for MAE.")
