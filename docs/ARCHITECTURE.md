# System architecture

## Report-specified logical node set

| Node | Intended responsibility |
|---|---|
| `camera_node` | Acquire/re-publish RGB camera stream |
| `lidar_node` | Acquire/re-publish 2-D LiDAR scan |
| `sensor_sync_node` | Pair asynchronous sensor streams for the perception cycle |
| `camera_ai_node` | Camera encoder and camera-only occupancy output |
| `lidar_ai_node` | LiDAR encoder and LiDAR-only occupancy output |
| `fusion_node` | Concatenate 512-D and 256-D features and estimate fused occupancy |
| `prediction_node` | Optional future obstacle estimate |
| `navigation_node` | Simple reactive velocity command generation |
| `evaluation_node` | Compare estimated occupancy with ground truth |

## Reconstructed package interfaces

The current package relays raw inputs from `/camera/input` to `/camera/image_raw` and `/lidar/input` to `/scan`, then synchronises to `/sync/image` and `/sync/scan`. Perception nodes publish `nav_msgs/OccupancyGrid` messages; navigation publishes `geometry_msgs/Twist` on `/cmd_vel`.

## Interface mismatch that must remain visible

The report specifies a custom `ObstacleArray.msg` for several topics, including `/perception/obstacles` and `/prediction/obstacles`. The reconstructed package instead uses standard `nav_msgs/OccupancyGrid` messages and reconstructed topic names. No original `.msg` definition was supplied, so the two interfaces are not asserted to be equivalent. Reconcile this before claiming compatibility with the report's exact ROS graph.

## Model dimensions

```text
RGB image ──> CameraCNN ──> 512-D feature ─┐
                                          ├─ concatenate ─> 768-D
2-D scan ───> LiDAR CNN ──> 256-D feature ┘
                                                    │
                                         FC 256 → FC 128 → FC 400
                                                    │
                                              sigmoid / reshape
                                                    │
                                             20 × 20 occupancy
```

The exact trained weights and original layer-by-layer implementation are unavailable. The definitions in `src/fusion_perception/fusion_perception/models.py` are reconstructed model definitions with the documented feature/output dimensions.

## Runtime prerequisites

The launch file starts nodes only. It does not start Gazebo, spawn a robot, create sensor plugins, provide ground truth, publish TF transforms or supply the report's custom message package. Those are integration tasks, not hidden dependencies that this repository claims to solve.

## Reconstructed temporal prediction baselines

The repository contains two classical occupancy-grid prediction
implementations in `fusion_perception.prediction`:

- `ConstantVelocityGridPredictor`: estimates a single global
  displacement from the centroids of occupied cells in two grids.
  This treats all occupied cells as one aggregate and can therefore
  perform poorly when multiple obstacles move independently.
- `MultiObstacleGridPredictor`: identifies connected occupied
  components independently in the previous and current grids,
  calculates their centroids, and associates components using
  greedy nearest-centroid matching within a configurable distance
  threshold. Each matched current component is shifted according
  to its estimated displacement and the requested prediction steps.
  Unmatched current components remain at their observed positions.

The multi-obstacle implementation uses a default occupancy threshold
of 0.5 and a default maximum matching distance of 5 grid cells.
Its displacement and prediction horizon are expressed in grid cells,
not metres or metres per second.

This is a transparent classical motion-estimation baseline, not a
learned temporal network or a production multi-object tracker.
It does not maintain persistent object identities, model uncertainty,
handle occlusion or split/merge events, or guarantee robust matching
when obstacles cross or move close together. Its greedy association
is not a globally optimal assignment algorithm.

Synthetic unit tests cover stationary obstacles, independent
opposite-direction motion, multi-step projection, unmatched current
components, empty previous observations, and invalid prediction
steps. These tests establish selected algorithm behaviours on
controlled arrays; they do not establish prediction accuracy in
Gazebo or on physical sensors.

The current live fusion model has no verified trained checkpoint.
Consequently, its occupancy output is not suitable evidence for
meaningful obstacle prediction. The new predictor is kept separate
from the live ROS prediction node pending validation with meaningful
occupancy observations and controlled simulation experiments.

This implementation must not be described as a reproduction of the
report's learned temporal predictor.

## Synthetic multi-obstacle prediction evaluation

The classical `MultiObstacleGridPredictor` has been evaluated separately
from the live ROS prediction pipeline. The experiments compare stationary,
global-centroid and connected-component multi-obstacle prediction on
procedurally generated occupancy grids.

The evaluation includes clean independent-motion scenarios, stress cases
involving merging, crossing and missed detections, and noisy observations.
A repeated-seed study evaluates 30 noise realizations for one fixed motion
configuration. Paired bootstrap intervals compare the multi-obstacle
predictor against both baselines.

The results show that independent component motion estimation can help
under the tested synthetic conditions, but performance is scenario
dependent. In particular, component merging can destroy the individual
motion information needed for reliable prediction.

See
`experiments/multi_obstacle_prediction/EXPERIMENT_REPORT.md`
for the experiment design, numerical results and limitations.

These experiments do not validate the live learned fusion model, the
report's historical temporal predictor, Gazebo obstacle-motion prediction
or physical robot performance. The classical predictor remains separate
from the live ROS prediction node.
