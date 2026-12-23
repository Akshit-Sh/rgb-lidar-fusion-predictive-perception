# Research scope and contribution

## Research problem

Indoor differential-drive mobile robots need a short-range representation of nearby occupied space that is accurate and timely enough to support local reactive motion. RGB imagery carries appearance information but no direct metric range; planar 2-D LiDAR provides direct range but only in one scanning plane and without appearance information. The project studies whether these complementary signals can be combined through a modest feature-level architecture.

## Main research/engineering question

Within a bounded indoor Gazebo simulation, does learned feature-level fusion of RGB camera and 2-D LiDAR information improve local occupancy estimation and downstream reactive navigation relative to camera-only and LiDAR-only perception?

Secondary question: can a short history of fused observations improve near-future obstacle-position prediction relative to a constant-velocity baseline? The report treats this as optional and evaluates it separately from static perception and navigation.

## Aim

Design, implement and evaluate a modular ROS 2 and PyTorch perception/navigation software system for a simulated differential-drive robot, combining RGB camera and 2-D LiDAR through feature-level fusion to produce local occupancy estimates, with single-sensor baselines.

## Objectives from the report

1. Design independent camera and LiDAR convolutional perception branches for a 20 × 20 local occupancy grid.
2. Combine their 512-D and 256-D learned features into a 768-D representation and predict the occupancy grid.
3. Specify a modular ROS 2 architecture with nine nodes and synchronisation targeting 10 Hz.
4. Compare camera-only, LiDAR-only and fusion using precision, recall, IoU, F1, localisation error and latency.
5. Evaluate reactive navigation using success rate, collision rate, path length and completion time.
6. Optionally evaluate short-term temporal prediction separately.

## Intended technical contribution

The report positions the work as a practical system-engineering contribution: a modular ROS 2 software architecture and evaluation design integrating camera and LiDAR perception, occupancy estimation, reactive navigation and optional prediction, with single-modality baselines. It does not claim a novel fusion algorithm.

## Bounded environment and exclusions

**In scope:** simulated RGB camera; simulated 2-D LiDAR; feature-level fusion; per-frame 20 × 20 egocentric occupancy; modular ROS 2 architecture; reactive navigation in a bounded indoor room; optional short-term prediction.

**Out of scope:** physical robot deployment; SLAM/global mapping; full 3-D scene understanding; reinforcement-learning navigation; long-horizon forecasting; multi-robot coordination; autonomous-driving-scale scenarios.

## Evaluation design described by the report

- 120 simulated episodes, each with a 60-second sensor data-collection window.
- RGB camera nominally 640 × 480 at 30 FPS.
- 360-sample 2-D LiDAR nominally 20 Hz, with stated range 0.20–5.50 m.
- Synchronised observations at 10 Hz; 72,000 frames in total.
- Reported frame split: 50,400 training / 10,800 validation / 10,800 test (70/15/15).
- Camera feature 512-D; LiDAR feature 256-D; concatenated feature 768-D; output 20 × 20 occupancy.

These are **report-described protocol values**, not proof that the original data or runs are present in this repository. The original dataset and raw experimental evidence were not supplied. See `EVIDENCE_AND_RECONSTRUCTION_STATUS.md`.

## Current repository status

This repository reconstructs selected model, data, utility and ROS node components. It is not an independent reproduction of the report's original RGB–LiDAR fusion or navigation experiments. The full original episode split, original Gazebo world, original custom message definitions, learned temporal predictor and historical model checkpoints are unavailable.

A separate classical `MultiObstacleGridPredictor` baseline has been implemented and evaluated using procedurally generated occupancy grids. The evaluation includes clean-motion scenarios, merging, crossing, missed-detection and noisy-observation stress cases, and a 30-seed repeated-noise experiment for one fixed motion configuration. Paired bootstrap intervals were calculated for comparisons against stationary and global-centroid baselines. Results and limitations are documented in `experiments/multi_obstacle_prediction/EXPERIMENT_REPORT.md`.

These are controlled synthetic algorithm experiments, not validation against real camera/LiDAR observations or Gazebo obstacle-motion ground truth. The implementation is not the report's learned temporal predictor. No physical robot, navigation-safety or collision-avoidance performance claim follows from these results.
