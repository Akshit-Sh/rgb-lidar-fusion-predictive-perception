# Evidence, provenance and reconstruction status

## Why this document exists

The project report describes a frozen system design and records quantitative findings. The historical implementation and its raw experiment artefacts were not included in the materials used to prepare this repository. This repository is therefore a **new reconstruction**, not a recovered original codebase.

## Evidence categories

| Category | Meaning | Current status |
|---|---|---|
| Report specification | Architecture, dimensions, nominal sensor rates, dataset protocol and intended interfaces described in the report | Documented; not all interfaces are implemented identically |
| Reconstructed source | Code written to approximate selected architecture and utility contracts | Present in `src/` and `scripts/` |
| Offline software checks | Synthetic-input checks of tensor shapes, preprocessing, metrics, selected logic and file I/O | Present; see `verification/` |
| Original experimental evidence | Original data, rosbag2, checkpoints, training logs, Gazebo world, episode records and runtime captures | Not supplied |
| Independent reproduction | Fresh runs that regenerate report metrics from original-equivalent data and setup | Not achieved |
| ROS 2/Gazebo validation | Real ROS graph, QoS, TF, simulator and closed-loop robot tests | Pending; not verified |

## What the supplied reconstruction contains

- Nine ROS 2 Python node entry points.
- Camera and LiDAR encoders and a 768-dimensional feature-fusion head.
- Image and range preprocessing, occupancy metrics and NPZ data loading.
- A simple reactive navigation demonstrator.
- A constant-velocity occupancy-grid centroid predictor.
- Offline smoke tests and a small test suite.

## Material differences and limitations

1. **Message interface:** the report specifies a custom `ObstacleArray.msg` interface. The reconstructed package uses `nav_msgs/OccupancyGrid` for occupancy outputs. No custom message definition was supplied; interface equivalence is not established.
2. **Simulation assets:** no original Gazebo world, robot URDF/SDF, sensor plugins or ground-truth publisher were supplied. The launch file does not create these assets.
3. **Sensor sources:** reconstructed relay nodes expect `/camera/input` and `/lidar/input`.
4. **Model weights:** no trained checkpoints were supplied. Uninitialised model instances have random weights and are not meaningful perception systems until trained on labelled data.
5. **Training:** the included training utility is a new utility. It does not reproduce the historical training procedure, original split, training curves or checkpoints.
6. **Fusion training:** fusion mode trains the reconstructed encoders and fusion head jointly from the supplied occupancy labels. This is a practical reconstruction choice, not proof of the original training strategy.
7. **Prediction:** the reconstructed predictor is a transparent constant-velocity centroid baseline, not the report's learned temporal model.
8. **Navigation:** the reconstructed controller is a simple local reactive demonstrator, not a verified reproduction of the report's closed-loop navigation experiment or a global planner.
9. **Timing and evaluation:** no latency, localisation-error, navigation-episode or prediction result should be claimed from synthetic smoke tests.
10. **Dataset split:** the report describes 120 simulated episodes, 72,000 synchronised frames and a 70/15/15 split. The training script's deterministic random frame split is not equivalent to an episode-wise split and is not the original experiment.

## Report-transcribed numbers

The CSV in `results/locked_manuscript_values_NOT_REPRODUCED.csv` is a transcription of values stated in the report. It is deliberately named and documented as not reproduced. These values must not be presented as outputs of this code.

## Verification evidence

`verification/TEST_SUMMARY.md` records the reconstruction-only checks performed on the supplied archive, including the environment, commands, observed results, blocked tests and known defects. The check suite reported 163 assertion-level PASS outcomes, 0 FAIL outcomes, 22 OBSERVE outcomes and 6 NOT_IMPLEMENTED outcomes, in addition to 3/3 package tests when the package was importable and a passing offline smoke test. This is not a claim that the full system is correct: the check report explicitly notes one pytest import-path failure, mock-only navigation tests, and no ROS 2, Gazebo, colcon or original-data validation.

## Safe wording for CVs, papers and applications

Prefer: “Developed a reconstructed ROS 2/PyTorch software package implementing camera and 2-D LiDAR encoders, feature-level fusion, occupancy-grid utilities and synthetic-input checks, based on the architecture documented in an MCA project report.”

Do not claim that this repository independently achieved the report's perception, navigation, latency or prediction metrics. If the original data and run artefacts are later recovered, add a separate reproduction protocol and raw outputs before upgrading any claim.
