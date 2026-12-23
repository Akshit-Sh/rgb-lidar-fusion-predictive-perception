# Repository inventory

- ROS 2 `ament_python` package with nine reconstructed node entry points.
- PyTorch camera CNN, 1-D LiDAR CNN and feature-level fusion head.
- RGB/LiDAR preprocessing, NPZ data validation, binary occupancy metrics and constant-velocity grid baseline.
- Reconstructed camera-only, LiDAR-only and joint fusion training utility; NPZ prediction evaluation utility.
- Synthetic unit-test fixture and offline smoke test.
- Mermaid architecture and workflow diagrams.
- Manuscript-transcribed reference charts and metrics, explicitly not reproduced.
- Evidence/provenance statement, dataset schema, reproduction runbook and validation checklist.
- Reconstruction-only source audit and logs under `verification/`.

## Checks run while preparing this repository

- `python -m compileall -q src scripts tests`: passed.
- `pytest -q`: 7 passed.
- `python scripts/smoke_test.py`: passed (synthetic inputs only).
- One-epoch CPU training smoke run for `camera`, `lidar` and `fusion` on the 24-sample synthetic fixture: all commands completed and emitted checkpoint files plus metadata. These are smoke tests, not useful learned models or research results.

## Not verified

- ROS 2 Humble build, rosdep, DDS/QoS, TF2 or real topic operation.
- Gazebo world, robot model, sensor plugins or closed-loop navigation.
- Original dataset, original training split/checkpoints/logs, original rosbag2 or raw experiment records.
- Reproduction of any manuscript perception, navigation, latency, localisation or prediction metric.

See `docs/EVIDENCE_AND_RECONSTRUCTION_STATUS.md` and `verification/TEST_SUMMARY.md` for the detailed distinction between software checks and experimental validation.
