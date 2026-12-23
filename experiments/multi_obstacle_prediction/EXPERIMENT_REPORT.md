# Multi-Obstacle Occupancy-Grid Prediction: Experimental Report

## 1. Research objective

This experiment evaluates whether estimating motion independently for connected
occupied components improves short-horizon occupancy-grid prediction compared
with stationary and global-centroid constant-velocity baselines.

The proposed method is a classical algorithmic baseline. It is not a learned
temporal prediction network or a persistent multi-object tracker.

## 2. Methods

### 2.1 Compared predictors

1. **Stationary:** copies the latest observed occupancy grid into the future.
2. **Global centroid:** estimates one displacement from the aggregate occupied
   region in two observations and shifts the current grid.
3. **Multi-obstacle:** extracts connected components, associates previous and
   current components using greedy nearest-centroid matching, and shifts each
   matched current component independently. Unmatched current components
   remain at their observed positions.

The multi-obstacle predictor uses an occupancy threshold of 0.5 and a maximum
matching distance of 5 grid cells.

### 2.2 Evaluation data

The experiments use procedurally generated 40 x 40 occupancy grids containing
3 x 3 obstacles. They do not use the original project dataset or real sensor
observations.

Three evaluation phases were performed:

- Clean-motion evaluation: five deterministic motion scenarios.
- Stress evaluation: merging, crossing/overlap, missed detection and noisy
  observations.
- Repeated noise evaluation: 30 deterministic noise realizations for one
  fixed two-obstacle motion configuration.

The noise model uses 10% occupied-cell dropout and 0.5% false-positive
probability among empty cells. Future ground-truth grids are clean.

### 2.3 Metrics and statistical analysis

Forecast horizons are one and two frames beyond the current observation.

Metrics are Intersection over Union (IoU), precision, recall, F1 score and
full-grid mean absolute error (MAE).

Repeated-noise results report means and sample standard deviations across
30 seed pairs. Paired bootstrap confidence intervals use 10,000 resamples
of the 30 paired realizations, with random seed 20261225. Intervals are
percentile 95% confidence intervals.

## 3. Clean-motion evaluation

Five deterministic scenarios were evaluated: single horizontal motion,
opposite directions, different directions, moving plus stationary, and
three independent obstacles.

| Predictor | Horizon | Mean IoU | Mean F1 | Mean MAE |
|---|---:|---:|---:|---:|
| Stationary | 1 | 0.5040 | 0.6630 | 0.00775 |
| Stationary | 2 | 0.2348 | 0.3630 | 0.01450 |
| Global centroid | 1 | 0.6040 | 0.7296 | 0.00700 |
| Global centroid | 2 | 0.3948 | 0.4963 | 0.01300 |
| Multi-obstacle | 1 | 1.0000 | 1.0000 | 0.00000 |
| Multi-obstacle | 2 | 1.0000 | 1.0000 | 0.00000 |

The perfect multi-obstacle scores are expected under these idealized
constant-velocity trajectories, with clean observations and separated
components. They do not establish general tracking performance.

## 4. Stress-scenario evaluation

Four stress scenarios were evaluated using three predictors and two
forecast horizons.

| Predictor | Horizon | Mean IoU | Mean F1 | Mean MAE |
|---|---:|---:|---:|---:|
| Stationary | 1 | 0.3057 | 0.4175 | 0.01172 |
| Stationary | 2 | 0.4360 | 0.5254 | 0.01094 |
| Global centroid | 1 | 0.2104 | 0.2745 | 0.01313 |
| Global centroid | 2 | 0.3806 | 0.4275 | 0.01156 |
| Multi-obstacle | 1 | 0.5417 | 0.6548 | 0.00609 |
| Multi-obstacle | 2 | 0.4358 | 0.5145 | 0.01141 |

### 4.1 Scenario-level observations

**Merging:** The multi-obstacle predictor obtains IoU 0.1667 at horizon 1
and 0.0000 at horizon 2. When two obstacles touch, connected-component
labelling represents them as one component, losing their separate motion
estimates.

**Crossing/overlap:** The multi-obstacle predictor obtains IoU 1.0000 at
both horizons. At horizon 2, all three predictors obtain IoU 1.0000 because
the future occupancy coincides with the current occupancy in this particular
trajectory. This is not evidence of general crossing robustness.

**Missed detection:** The multi-obstacle predictor obtains IoU 0.5000 at
both horizons. It does not reconstruct the missing obstacle's trajectory.

**Noisy observations:** The multi-obstacle predictor obtains IoU 0.5000 at
horizon 1 and 0.2432 at horizon 2 in the initial noise realization. This
motivated the repeated-seed evaluation.

The stress macro averages are descriptive only. They combine four different
failure conditions, each represented by one deterministic configuration.

## 5. Repeated-seed noise evaluation

Thirty deterministic noise realizations were evaluated. Each realization
uses separate seeds for previous and current observations. There are
180 evaluations in total: 30 realizations, three predictors and two
forecast horizons.

### 5.1 Results

Values are mean ± sample standard deviation across 30 realizations.

| Predictor | Horizon | IoU | F1 | MAE |
|---|---:|---:|---:|---:|
| Stationary | 1 | 0.3482 ± 0.0470 | 0.5147 ± 0.0528 | 0.01258 ± 0.00176 |
| Global centroid | 1 | 0.1202 ± 0.1177 | 0.1969 ± 0.1743 | 0.02021 ± 0.00406 |
| Multi-obstacle | 1 | 0.6322 ± 0.1013 | 0.7698 ± 0.0807 | 0.00596 ± 0.00219 |
| Stationary | 2 | 0.1510 ± 0.0247 | 0.2616 ± 0.0378 | 0.01913 ± 0.00165 |
| Global centroid | 2 | 0.0374 ± 0.0531 | 0.0674 ± 0.0945 | 0.02285 ± 0.00257 |
| Multi-obstacle | 2 | 0.5547 ± 0.1449 | 0.7021 ± 0.1282 | 0.00748 ± 0.00303 |

Within this fixed synthetic motion configuration and noise model, the
multi-obstacle predictor has higher mean IoU and F1 and lower mean MAE than
both baselines at both forecast horizons.

### 5.2 Paired bootstrap comparisons

Differences are calculated as multi-obstacle minus baseline. Positive IoU
and F1 differences and negative MAE differences favour multi-obstacle
prediction.

| Horizon | Baseline | Metric | Mean difference | 95% CI |
|---|---|---|---:|---:|
| 1 | Stationary | IoU | +0.28403 | [+0.25774, +0.30767] |
| 1 | Stationary | F1 | +0.25511 | [+0.23531, +0.27220] |
| 1 | Stationary | MAE | -0.00663 | [-0.00710, -0.00610] |
| 1 | Global | IoU | +0.51201 | [+0.45774, +0.56165] |
| 1 | Global | F1 | +0.57289 | [+0.50413, +0.63864] |
| 1 | Global | MAE | -0.01425 | [-0.01573, -0.01269] |
| 2 | Stationary | IoU | +0.40364 | [+0.34798, +0.45529] |
| 2 | Stationary | F1 | +0.44043 | [+0.38821, +0.48686] |
| 2 | Stationary | MAE | -0.01165 | [-0.01290, -0.01027] |
| 2 | Global | IoU | +0.51727 | [+0.46391, +0.56919] |
| 2 | Global | F1 | +0.63466 | [+0.57938, +0.68692] |
| 2 | Global | MAE | -0.01538 | [-0.01665, -0.01404] |

All 12 intervals exclude zero in the direction favouring multi-obstacle
prediction. These intervals describe variation across paired noise
realizations, not generalisation across independent motion configurations.
No formal p-values or multiplicity adjustment are claimed.

The complete 12-row comparison table, including paired sample counts,
bootstrap sample counts, random seed and confidence-interval bounds, is
saved in
`results/multi_obstacle_prediction/noise_sweep/paired_bootstrap_comparisons.csv`.

## 6. Limitations

1. All evaluation grids and ground truth are procedurally generated.
2. No real camera or LiDAR observations are used.
3. No controlled Gazebo obstacle-motion ground-truth validation has been
   completed.
4. The repeated-seed study uses one motion configuration and one noise model.
5. Association uses greedy nearest-centroid matching, not globally optimal
   assignment.
6. Connected-component merging and splitting can destroy motion information.
7. The method has no persistent identities, uncertainty model, explicit
   occlusion handling or learned temporal representation.
8. Forecast horizons use frames and grid-cell displacement, not calibrated
   physical time or metres.
9. No navigation or collision-avoidance performance claim follows from
   these experiments.
10. The reconstructed live fusion network has no verified trained
    checkpoint. These results must not be attributed to its live output.

## 7. Conclusion

The controlled synthetic experiments indicate that independent
connected-component motion estimation can improve short-horizon occupancy
prediction over stationary and global-centroid baselines under the tested
clean-motion scenarios and repeated synthetic noise conditions.

The stress evaluation also exposes a substantial merging failure. The
results support further investigation of temporal association and
merge-aware tracking, rather than a claim of a generally robust
multi-object predictor.

The next validation stage should broaden obstacle trajectories and noise
conditions, then compare predictions with controlled Gazebo ground truth
before integrating the algorithm into a safety-relevant navigation
pipeline.

## 8. Reproduction commands

Run from the repository root:

```bash
PYTHONPATH=src/fusion_perception:experiments/multi_obstacle_prediction python3 experiments/multi_obstacle_prediction/run_experiment.py

PYTHONPATH=src/fusion_perception:experiments/multi_obstacle_prediction python3 experiments/multi_obstacle_prediction/run_robustness.py

PYTHONPATH=src/fusion_perception:experiments/multi_obstacle_prediction python3 experiments/multi_obstacle_prediction/run_noise_sweep.py

PYTHONPATH=src/fusion_perception:experiments/multi_obstacle_prediction python3 experiments/multi_obstacle_prediction/analyse_noise_sweep.py
```

The corresponding CSV and JSON outputs are stored under `results/multi_obstacle_prediction/`.
