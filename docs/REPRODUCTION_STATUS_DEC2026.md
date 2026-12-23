# Engineering completion status (December 2026)

| Requested item | Current result | Evidence boundary |
|---|---|---|
| Original 72,000-frame dataset | Not recoverable from supplied report; procedural 72,000-sample surrogate generator added | Surrogate is not the original and is not Gazebo-generated |
| Original Gazebo world and robot | Not supplied; new Gazebo Classic world and robot SDF added | New reconstruction fixture, not historical assets |
| Original checkpoints | Not supplied; deterministic training utilities remain available | Newly trained weights must be generated and labelled as new runs |
| Original `ObstacleArray` message | Not supplied; a documented compatible reconstruction interface added | Exact historical field definitions cannot be asserted without original `.msg` source |
| ROS 2 Humble build | Not run in this environment | This runtime has no `ros2`, `colcon`, or ROS installation |
| Gazebo end-to-end | Not run in this environment | No Gazebo executable or ROS-Gazebo plugins available |
| Independent thesis metric reproduction | Not possible from the supplied materials | Requires original data, split, labels, checkpoints/training recipe and episode protocol |

## New artifacts

- `simulation/gazebo_classic/worlds/indoor_fusion.world`
- `simulation/gazebo_classic/models/fusion_robot/model.sdf`
- `src/obstacle_msgs/msg/Obstacle.msg`
- `src/obstacle_msgs/msg/ObstacleArray.msg`
- `scripts/generate_synthetic_dataset.py`
- `ObstacleArrayAdapter` ROS node, publishing `/perception/obstacles` while retaining `/perception/occupancy`

## Local checks completed

- Dataset generator smoke run: 2 episodes × 3 frames; expected shapes verified (`camera`: N×64×64×3 uint8, `lidar`: N×360 float32, `occupancy`: N×20×20 uint8).
- Python compile check completed.
- Existing pytest suite: 7 passed.
- ROS 2 / Gazebo / colcon checks: blocked because those tools are absent from the execution environment.

## Remaining prerequisites for true end-to-end completion

1. Run on Ubuntu 22.04 with ROS 2 Humble and Gazebo Classic 11, or provide access to such a machine/container.
2. Verify the Gazebo ROS plugin topics, frame IDs, TF, rates, and velocity actuation.
3. Capture simulator-produced paired frames and ground-truth occupancy; replace the procedural surrogate for scientific evaluation.
4. Freeze episode-level splits and run all three configurations with multiple seeds.
5. Archive raw predictions, labels, training logs, latency traces and navigation episode outcomes.
6. Compare fresh results with manuscript-reported values only after the full protocol is aligned.
