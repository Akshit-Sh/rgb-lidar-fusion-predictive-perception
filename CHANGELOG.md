# Changelog

## 1.1.0 — repository preparation
- Reorganised the reconstructed source into a research-oriented repository with explicit evidence/provenance documentation.
- Fixed floating-point RGB preprocessing for inputs already normalised to [0,1].
- Added stricter NPZ dataset shape and occupancy-range validation.
- Reworked training preprocessing so camera training and inference use the same resize/normalisation path.
- Added a joint camera + LiDAR + fusion-head training mode with checkpoint files compatible with the reconstructed ROS node loaders and JSON run metadata.
- Added synthetic fixtures and expanded offline tests.
- Added package pytest path configuration and declared the launch_ros runtime dependency.
- Preserved the original report's numerical values only as explicitly labelled, not-reproduced reference values.

## 1.0.0 — initial reconstruction
- Added reconstructed ROS 2 nodes, PyTorch models, preprocessing, metrics, prediction baseline, dataset utilities and diagrams.

## 0.2.0 - engineering completion pass

- Added a procedural paired RGB/LiDAR/occupancy dataset generator with deterministic episode-disjoint splits and checksums.
- Added split-packing utility and explicit external validation-dataset support in training.
- Added a new Gazebo Classic indoor world and differential-drive robot SDF with nominal camera/LiDAR rates.
- Added reconstructed `obstacle_msgs` ROS interface definitions and an occupancy-to-obstacle-array adapter node.
- Added simulation, dataset provenance and reproduction-status documentation.
- Expanded offline tests to 8 passing tests.
- ROS 2 Humble/colcon/Gazebo runtime remains unverified because the current environment does not contain ROS 2 or Gazebo.
