# Reconstruction checks — test summary

**Subject:** `MCSP232_RGB_LiDAR_Fusion_Project_COMPLETE_RECONSTRUCTION.zip` (SHA-256 `a07c6f4a…3892`, 52 files).
**Run:** 2026-11-20, Linux x86-64, CPU only, Python 3.13.18, torch 2.15.0, numpy 2.5.3, OpenCV 5.0.0, pytest 9.1.1 (`logs/00_environment.log`).
**Re-run command:** `ZIP=<archive> PY=<python-with-deps> scripts/run_all.sh`

## What these checks are — and are not
- They are **reconstruction software checks** on the code in this archive, using **synthetic** inputs written for this run (`inputs/`, seed 2026) and hand-derived expected values.
- They are **not** the manuscript-reported experiments. No manuscript number was reproduced, and none of these results may be cited as experimental evidence for the manuscript.
- They are **not** ROS 2, Gazebo, DDS/QoS or colcon validation. ROS 2, colcon and Gazebo are not installed here (`logs/00_environment.log`).
- They are **not** TC-01–TC-16. No check is mapped to a TC id, because none of the corresponding full tests (which need a robot, world, bags and trials) was performed. Check ids are `RC-xx-yy`.

## Result by requested item
| # | Item | Outcome | Evidence |
|---|---|---|---|
| 1 | Python syntax | **PASSED** — 13/13 main-tree `.py` files parse; also 15/15 in the retained inner starter ZIP; YAML and `package.xml` parse; 9/9 entry points resolve to functions | `logs/10_*`, RC-10-01…07 |
| 2 | Existing package tests | **PASSED with a caveat** — 3/3 pass when the package is importable (`21b` PYTHONPATH, `21c` run from package dir). **FAILED to collect (exit 2)** when run from elsewhere with no PYTHONPATH (`21a`): `ModuleNotFoundError: No module named 'fusion_perception'`. The package is not pip-installed and has no `conftest.py`/pytest path config. | `logs/21a,21b,21c`, `outputs/pytest_*.xml` |
| 2b | Repo's own `scripts/smoke_test.py` | **PASSED** (exit 0) | `logs/22_*` |
| 3 | Camera / LiDAR / fusion smoke tests | **PASSED** — batch 1 and 4; outputs finite and in [0,1]; deterministic in eval mode; joint backward reaches all parameters; state-dict round-trip with `weights_only=True`; raw 480×640 frame + 360 beams → preprocessing → fusion grid | `logs/20_models.log` (23 pass) |
| 4 | Dimensions | **PASSED** — camera 512-D, LiDAR 256-D, fusion input 768-D (read from the real tensor entering the first fusion layer via a forward hook), head 768→256→128→400; wrong-dim inputs raise `ValueError`; matches `project.yaml` | RC-20-01…12 |
| 5 | 20×20 occupancy | **PASSED** — camera-only, LiDAR-only and fusion each give (B,20,20) in [0,1]; `OccupancyGrid` messages (mock) are 20×20 @ 0.25 m, 400 int values in [0,100] | RC-20-03…05, RC-60-A/F |
| 6 | RGB / LiDAR preprocessing | **PASSED** — see *Preprocessing* below | `logs/30_*` (28 pass) |
| 7 | Precision / recall / IoU / F1 | **PASSED** — 6 hand-computed geometric cases, threshold boundary (≥0.5 inclusive), batch micro-aggregation, 200 random grids vs an independent cell-loop reference (max abs diff 0), `evaluate_npz.py` CSV vs hand derivation (tp 21, fp 4, fn 4, tn 771, P=R=F1=0.84, IoU=21/29) | `logs/40_*`, `logs/74_*`, `logs/75_*` |
| 8 | Constant-velocity baseline | **PASSED** — exact translation for ±x, ±y, diagonal, multi-step, static, empty, edge clipping without wrap-around; baseline IoU 1.0 vs persistence IoU 8/24 on a synthetic linear-motion case | `logs/50_*` (18 pass) |
| 9 | Reactive navigation | **PASSED, via mock only** — the logic lives inside a ROS `Node` callback and is not importable without ROS. It was exercised by running the *real* `Navigation.cb` against fake `rclpy`/message classes. 14 cases: threshold 65 inclusive, all four ROI edges, outside-ROI cells, unknown (−1), parameter override. | `logs/60_*`, RC-60-N* |

Totals across the check scripts: **163 PASS, 0 FAIL, 22 OBSERVE, 6 NOT_IMPLEMENTED** (`results_table.md`, `results_summary.csv`). Plus 3/3 package tests (when importable) and the repo smoke test. `PASS` means "behaves as specified in the assertion I wrote", which is narrower than "the system is correct".

**Negative controls** (`logs/95_negative_controls.log`): five deliberately broken copies of the source (wrong IoU formula, flipped prediction direction, wrong LiDAR normalisation, navigation ROI moved behind the robot, wrong fusion layer width). All five were detected. Four produced FAIL assertions. The fusion-width mutant was caught only by an unhandled shape-mismatch crash (exit 1, no FAIL line). The original tree's SHA-256 manifest was identical before and after all checks (`logs/80_*`).

## Passed / failed / blocked / not implemented
**Passed:** items 1–9 above (item 2 with the invocation caveat; item 9 mock-only).

**Failed:** one thing — `pytest` cannot find the package when invoked without PYTHONPATH or from outside the package directory (`21a`). No assertion failures anywhere.

**Blocked (could not be done here):**
- ROS 2 Humble / `colcon build` / `rosdep` / real topic, QoS and TF behaviour — ROS not installed.
- Gazebo and any end-to-end navigation trial — no world, robot model or plugins in the archive.
- Training or evaluating on real data, re-running manuscript metrics, latency or localisation-error measurement — no dataset, bags or checkpoints supplied. Latency was deliberately not measured.
- Any TC-01–TC-16 test.

**Not implemented in the code (confirmed by static search, `RC-11-*`):**
- `ObstacleArray.msg`: no `.msg`/`.srv`/`CMakeLists.txt` exists and no code mentions it. The code uses `nav_msgs/OccupancyGrid` (4 publishers). This is a reconstruction design decision; equivalence with `ObstacleArray` is not shown or claimed.
- Learned temporal predictor: none. `prediction.py` imports only numpy and contains a non-learned constant-velocity centroid baseline. It must not be described as the manuscript's learned predictor.
- Fusion-head training script (the training script accepts only `camera` or `lidar`).
- Goal-seeking navigation (`goal_threshold_m` appears only in `project.yaml`), turn-direction choice, speed scaling.
- Loading `project.yaml` at runtime: no code reads it, so its values are documentation; nodes use hard-coded defaults. They currently agree with the YAML (checked).

## Observations worth fixing or disclosing (none scored as failures)
- **Train/inference preprocessing mismatch:** `train_models.py` calls neither `preprocess_camera` nor `preprocess_lidar`. Camera frames are not resized to 256×256 in training, though inference resizes. The CNN accepts any size, so no error is raised. The LiDAR inline normalisation was verified numerically equal to `preprocess_lidar`. The camera `x.max()>1` scaling heuristic is dataset-dependent.
- **`preprocess_camera` float hazard:** a float image already in [0,1] is truncated to uint8 and becomes black. Safe for the node (rgb8 → uint8), unsafe for other callers.
- **Metrics 0/0 convention:** all-empty prediction and ground truth give P=R=IoU=F1=0, not 1. Must be stated if empty frames occur.
- **Baseline limitation:** one global centroid shift is applied to the whole grid; two objects moving in opposite directions yield no motion. Fractional shifts are rounded half-to-even; `steps` is truncated with `int()` and unvalidated.
- **Sync tolerance edge:** stamps exactly 50 ms apart are rejected due to float subtraction (0.05000000000000071 > 0.05). Evaluation node pairs perception and ground truth by arrival order, not timestamp.
- **Navigation:** the ROI (rows 8–11, cols 12–17) corresponds to x 0.5–2.0 m, y ±0.5 m only if the grid has column = +x and row = +y in `base_link`. That convention is unverified against a real sensor or world. The robot can only turn in the +z direction when blocked.
- **Packaging:** `package.xml` has no `launch_ros` exec_depend although the launch file imports it (static observation; colcon not run).
- `load_dataset` validates shapes and keys only, not value ranges.
- The ZIP ships a stale `.pytest_cache` from the packager's own run.

## Consistency with the package's own claims
`PROJECT_INVENTORY.md` states syntax passed, 3 tests passed and the smoke test produced 512-D / 256-D / 20×20. All three reproduced independently. Its "not validated" list (ROS, Gazebo, real training, manuscript metrics) is accurate, and it remains true after these checks.

## Files
`SOURCE_INVENTORY.md`, `source_inventory.csv` · `results_table.md`, `results_summary.csv/json` · `logs/` (command, cwd, UTC times, output, exit code per step; `exit_codes.csv`) · `outputs/` (per-check JSON, JUnit XML, evaluation CSV, before/after source hashes) · `inputs/` (synthetic NPZs) · `scripts/` (all check code, `run_all.sh`).
