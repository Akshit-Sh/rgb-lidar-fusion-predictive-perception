# Check results table (auto-generated)

## Step exit codes

| Step | Exit code |
|---|---:|
| `00_environment` | 0 |
| `01_tree_hash_before` | 0 |
| `05_inventory` | 0 |
| `10_syntax_and_static` | 0 |
| `11_interface_and_scope` | 0 |
| `21a_pytest_no_pythonpath` | 2 |
| `21b_pytest_with_pythonpath` | 0 |
| `21c_pytest_from_package_dir` | 0 |
| `22_repo_smoke_test_script` | 0 |
| `20_models` | 0 |
| `30_preprocess` | 0 |
| `40_metrics` | 0 |
| `50_const_velocity` | 0 |
| `60_mock_ros_nodes` | 0 |
| `70_make_synthetic_npz` | 0 |
| `71_data_io` | 0 |
| `72_train_camera` | 0 |
| `73_train_lidar` | 0 |
| `74_evaluate_npz` | 0 |
| `75_verify_pipeline_outputs` | 0 |
| `80_tree_hash_after` | 0 |
| `95_negative_controls` | 0 |

## Per-script counts of individual assertions

| Script | PASS | FAIL | OBSERVE | NOT_IMPLEMENTED |
|---|---:|---:|---:|---:|
| `10_syntax_and_static` | 7 | 0 | 2 | 0 |
| `11_interface_and_scope` | 6 | 0 | 1 | 5 |
| `20_models` | 23 | 0 | 5 | 0 |
| `30_preprocess` | 28 | 0 | 2 | 0 |
| `40_metrics` | 20 | 0 | 1 | 0 |
| `50_const_velocity` | 18 | 0 | 3 | 0 |
| `60_mock_ros_nodes` | 45 | 0 | 3 | 1 |
| `71_data_io` | 8 | 0 | 1 | 0 |
| `75_verify_pipeline_outputs` | 8 | 0 | 4 | 0 |
| **total** | 163 | 0 | 22 | 6 |

## NOT_IMPLEMENTED items

| ID | Description | Observed | Note |
|---|---|---|---|
| RC-11-06 | ObstacleArray.msg custom message / ObstacleArray publisher | 'no definition, no usage' | OccupancyGrid (dense 20x20 raster) is a reconstruction design decision, NOT shown equivalent to ObstacleArray |
| RC-11-09 | learned temporal occupancy predictor (model + training + checkpoint) | 'none found' | Only ConstantVelocityGridPredictor exists; it is a non-learned baseline and must not be described as the manuscript's learned predictor |
| RC-11-10 | fusion-head training script | ['smoke_test.py', 'evaluate_npz.py', 'train_models.py'] | train_models.py accepts --config camera/lidar only (confirmed in 72/73 logs); docs state fusion-head training is not implemented |
| RC-11-11 | goal-seeking / goal_threshold_m handling in navigation | "files containing 'goal' (py/yaml): ['project.yaml']" | navigation_node only publishes forward-or-turn based on a forward ROI |
| RC-11-12 | Gazebo world / robot model / sensor plugins / ROS 2 workspace build | [] | none supplied |
| RC-60-N15 | goal pursuit, turn-direction choice, obstacle-distance speed scaling, recovery behaviours | 'node emits only (0.2,0) or (0,+0.6)' | reactive demonstrator only; not the manuscript's navigation experiment |

## OBSERVE items

| ID | Description | Observed | Note |
|---|---|---|---|
| RC-10-08 | launch file imports launch_ros; package.xml exec_depends on launch_ros? | False | static observation only; colcon/rosdep not run |
| RC-10-09 | project.yaml is read by any python source? (grep 'yaml' in package/scripts) | False | False => config/project.yaml values are documentation only; nodes use hard-coded defaults |
| RC-11-03 | documents mentioning ObstacleArray (all caveats, no definition) | ['README.md', 'docs/EVIDENCE_AND_RECONSTRUCTION_STATUS.md', 'docs/VERIFICATION_CHECKLIST.md'] |  |
| RC-20-00 | torch version / device | '2.15.0+cu132 cpu' | synthetic random weights; outputs are NOT meaningful perception |
| RC-20-16 | parameter counts (camera, lidar, fusion head) | [1347536, 265168, 281360] |  |
| RC-20-17 | CameraCNN accepts non-256 inputs? 64x64 and 480x640 feature shapes | [(1, 512), (1, 512)] | adaptive pooling makes the model size-agnostic, so the training script's lack of a 256x256 resize is not caught by shape errors |
| RC-20-18 | LidarCNN accepts 180/360/720 beams? feature shapes | [(1, 256), (1, 256), (1, 256)] |  |
| RC-20-19 | random-weight fusion output mean on random inputs (should be ~0.5; shows weights are untrained) | 0.4984073340892792 |  |
| RC-30-15 | float image already scaled to [0,1] (all pixels 0.5) -> output max | 0.0 | HAZARD: float inputs are treated as 0-255 and truncated to uint8, so a [0,1]-scaled float image becomes black. Safe for the node (cv_bridge rgb8 gives uint8); unsafe for ad-hoc callers |
| RC-30-26 | mapping policy for NaN/inf | "NaN and +inf treated as 'no return = max range'" | reasonable for LaserScan 'inf' but an assumption; real Gazebo scans not tested |
| RC-40-07 | empty prediction vs empty gt (0/0 case) -> precision,recall,iou,f1 | [0.0, 0.0, 0.0, 0.0] | implementation convention returns 0.0 (mathematically undefined; some protocols score 1.0). Must be stated if empty frames occur in real data |
| RC-50-18 | two objects moving in opposite directions: prediction == current (global centroid shift is ~0)? | True | LIMITATION: baseline applies ONE global centroid shift to the whole grid; it cannot model independent object motion. A learned temporal predictor is a different thing and is NOT implemented here |
| RC-50-19 | fractional centroid shift (+0.5 col) -> columns occupied in prediction | [6, 7] | np.rint rounds half-to-even; sub-cell motion is quantised |
| RC-50-20 | steps given as float 1.9 -> int() truncation: same as steps=1? | True | no validation of 'steps' |
| RC-60-N14 | ROI physical extent from node's own grid origin (-2.5,-2.5) / 0.25 m: rows 8:12, cols 12:18 | {'x_m': (0.5, 2.0), 'y_m': (-0.5, 0.5)} | assumes grid column=+x(forward) and row=+y in base_link; orientation convention is NOT verified against a real sensor/world |
| RC-60-S08 | stamps EXACTLY 50 ms apart (tolerance boundary): published? | (0, 0) | float subtraction of sec+nanosec*1e-9 gives 0.0500000000000007 > 0.05, so the nominally-inclusive boundary is rejected; minor, noted not scored |
| RC-60-E04 | evaluation pairs by ARRIVAL ORDER (latest perception vs next GT), not by timestamp; older frame silently dropped | True | not timestamp-matched; real runs need a documented pairing rule |
| RC-71-09 | value-range validation (occupancy in [0,1], camera dtype/range, lidar units) | 'not performed by load_dataset' | loader checks shapes/keys only; docs say occupancy must be in [0,1] but this is not enforced |
| RC-75-05.camera | loss trajectory on synthetic RANDOM labels (train_loss by epoch) | [0.641395, 0.308456, 0.264905] | not evidence of learning or accuracy |
| RC-75-05.lidar | loss trajectory on synthetic RANDOM labels (train_loss by epoch) | [0.686168, 0.625955, 0.449721] | not evidence of learning or accuracy |
| RC-75-06 | train_models.py imports/calls preprocess_camera or preprocess_lidar? | (False, False) | training bypasses the inference preprocessing; camera frames are NOT resized to 256x256 in training (inference resizes), so training/inference input geometry can diverge |
| RC-75-08 | train_models camera scaling heuristic 'if x.max()>1: x/=255' on an all-ones uint8 dataset -> max after | 1.0 | heuristic keyed on dataset max: a uint8 dataset whose max pixel is <=1 would be left unscaled (edge case) |
