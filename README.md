# Multimodal Predictive Perception for Autonomous Mobile Robots

**RGB camera + 2-D LiDAR feature-level fusion | ROS 2 | PyTorch | local occupancy estimation**

This repository contains a **reconstructed, research-oriented implementation** of the software architecture described in the MCSP-232 project report. It is intended to make the documented model interfaces, preprocessing, data format, evaluation utilities and ROS 2 node structure inspectable and runnable where dependencies and input data are available.

> [!IMPORTANT]
> **Evidence and reproducibility notice.** This is not the recovered historical source code. The original 72,000-frame dataset, Gazebo world/robot model, rosbag2 recordings, trained checkpoints, original training logs and raw experiment records were not supplied with the report. The numerical results in the report are retained as *manuscript-reported reference values* only; this repository has not reproduced them. The included synthetic tests validate selected software contracts, not the original experiment. See [evidence status](docs/EVIDENCE_AND_RECONSTRUCTION_STATUS.md) before citing or interpreting anything.

## Research question

Within a bounded indoor Gazebo simulation, does learned feature-level fusion of RGB camera and 2-D LiDAR information improve local occupancy estimation and downstream reactive navigation relative to camera-only and LiDAR-only perception?

A secondary, optional question in the report concerns short-horizon obstacle-position prediction. The current reconstructed prediction component is a **constant-velocity occupancy-grid centroid baseline**, not the learned temporal predictor described in the report.

## System at a glance

- RGB input: nominally 640 × 480 at 30 Hz; resized to 256 × 256 for the camera encoder.
- 2-D LiDAR input: nominally 360 ranges at 20 Hz, clipped/normalised using the sensor range bounds.
- Synchronisation target: 10 Hz (the exact historical matching policy is not available).
- Camera encoder: 512-dimensional feature.
- LiDAR encoder: 256-dimensional feature.
- Feature concatenation: 768 dimensions.
- Fusion head: 768 → 256 → 128 → 400, reshaped to a 20 × 20 occupancy grid.
- Intended runtime architecture: the nine report-specified ROS 2 nodes plus a newly added custom-message adapter. The reconstructed ROS package currently uses standard `nav_msgs/OccupancyGrid` messages in places where the report specifies a custom `ObstacleArray`; these are **not claimed to be interface-equivalent**.

See the [research scope](docs/RESEARCH_SCOPE.md), [architecture notes](docs/ARCHITECTURE.md), [architecture diagrams](docs/diagrams/README.md), [dataset format](docs/DATASET_FORMAT.md), and [reproduction runbook](docs/REPRODUCTION_RUNBOOK.md).

## Repository layout

```text
.
├── src/fusion_perception/       # ROS 2 ament_python package, models and utilities
├── src/obstacle_msgs/           # Reconstructed ObstacleArray ROS interface package
├── simulation/                  # New Gazebo Classic world and robot SDF
├── scripts/                     # Offline smoke test, training and NPZ evaluation
├── tests/                       # Offline unit tests and synthetic fixtures
├── data/                        # Dataset instructions; no original dataset included
├── models/                      # Checkpoint instructions; no trained weights included
├── results/                     # Report-transcribed values, explicitly not reproduced
├── docs/                        # Scope, provenance, runbook, verification and diagrams
├── verification/                # Reconstruction-only check logs and summaries
├── bags/                        # rosbag2 instructions; no original bags included
└── reference/                   # Provenance note for supplied reconstruction archive
```

## Quick start: offline checks

Python 3.10–3.12 is recommended for the ROS 2 Humble environment. Install the Python dependencies in an isolated environment:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python scripts/smoke_test.py
PYTHONPATH=src/fusion_perception pytest -q
```

The smoke test and unit tests use synthetic inputs. They do not need ROS 2 or Gazebo. They do not train a model or reproduce a manuscript result.

## ROS 2 Humble workspace

On Ubuntu 22.04 with ROS 2 Humble installed:

```bash
sudo apt update
sudo apt install ros-humble-desktop ros-humble-cv-bridge \
  python3-colcon-common-extensions python3-rosdep
source /opt/ros/humble/setup.bash
python -m pip install -r requirements.txt
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
ros2 launch fusion_perception system.launch.py
```

This launch file starts reconstructed ROS nodes; it does **not** launch a Gazebo world or spawn a robot. The relay nodes expect sensor inputs on `/camera/input` and `/lidar/input`. You must provide a compatible robot/world, sensor plugins, topic remappings, frame conventions and ground-truth publisher. ROS 2/colcon/Gazebo end-to-end execution has not been verified in the supplied environment. See [verification checklist](docs/VERIFICATION_CHECKLIST.md).

## Dataset and model training

No original project dataset is included. A procedural 72,000-sample surrogate generator is now provided; it is explicitly not a Gazebo capture or the original dataset. See [dataset format and provenance](docs/DATASET_FORMAT.md). Prepare a paired NPZ dataset following [the exact schema and constraints](docs/DATASET_FORMAT.md). Then train one branch or the fused model:

```bash
python scripts/train_models.py --dataset /path/to/dataset.npz \
  --config camera --epochs 10 --output models
python scripts/train_models.py --dataset /path/to/dataset.npz \
  --config lidar --epochs 10 --output models
python scripts/train_models.py --dataset /path/to/dataset.npz \
  --config fusion --epochs 10 --output models
```

Training is a reconstructed utility, not a recreation of the report's unavailable training run. It uses a deterministic random train/validation split of the supplied NPZ; it does not create the report's 70/15/15 episode-level split. Do not train on the manuscript's aggregate metric table.

Evaluate a checkpoint-free or checkpoint-backed model using the NPZ evaluation script as documented in `scripts/evaluate_npz.py --help`. Record the dataset hash, split manifest, random seed, environment, checkpoint hash and command line alongside every experiment.

## Report-reported values (not reproduced)

The report's Table 9.2 states the following test metrics:

| Configuration | Precision | Recall | IoU | F1 | Localisation error | Latency |
|---|---:|---:|---:|---:|---:|---:|
| Camera-only | 0.820 | 0.790 | 0.673 | 0.805 | 0.38 m | 31.2 ms |
| LiDAR-only | 0.850 | 0.810 | 0.709 | 0.830 | 0.32 m | 22.7 ms |
| Fusion | 0.910 | 0.890 | 0.818 | 0.900 | 0.21 m | 37.6 ms |

The report's Table 9.5 also records navigation success/collision rates of 86.7%/13.3% for camera-only, 90.0%/10.0% for LiDAR-only and 95.8%/4.2% for fusion (120 episodes per configuration). These are **manuscript-reported values**, not measurements generated by this repository. See `results/locked_manuscript_values_NOT_REPRODUCED.csv` and [evidence status](docs/EVIDENCE_AND_RECONSTRUCTION_STATUS.md).

## Scope boundaries

Included in the report's intended scope: simulated RGB and 2-D LiDAR perception, feature-level fusion, local 20 × 20 occupancy estimation, ROS 2 modular architecture, reactive navigation and optional short-term prediction.

Explicitly outside the report's scope: physical robot deployment, SLAM/global mapping, full 3-D scene understanding, reinforcement-learning navigation, long-horizon trajectory forecasting and multi-robot coordination.

## Citation and source report

The project report is associated with the Zenodo record supplied by the author: <https://zenodo.org/records/22721365>. Please cite the archived report/record according to its Zenodo metadata. Do not treat this reconstructed code as the original experimental implementation.

## License

Apache-2.0 for the reconstructed source in this repository. This license does not grant rights to third-party datasets, simulator assets or report material; check their individual terms before redistribution.
