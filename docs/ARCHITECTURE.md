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
