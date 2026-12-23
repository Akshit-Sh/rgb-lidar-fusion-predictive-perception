# Reproduction and execution runbook

This runbook separates **offline software checks**, **training on a supplied dataset**, and **full ROS 2/Gazebo experiments**. Completing one does not imply the others are complete.

## A. Offline software checks

```bash
python -m pip install -r requirements.txt
python scripts/smoke_test.py
PYTHONPATH=src/fusion_perception pytest -q
```

Expected: deterministic model shape/finite-value checks and unit tests pass. Inputs are synthetic. No manuscript result is reproduced.

## B. Prepare a paired dataset

Follow `DATASET_FORMAT.md`. Keep paired RGB, LiDAR and occupancy samples aligned by sample index and timestamp. Save a manifest containing source, license, sample count, sensor settings, label-generation procedure, split assignment and SHA-256 hash. Do not use the report's aggregate result table as a dataset.

## C. Train reconstructed models

```bash
python scripts/train_models.py --dataset /absolute/path/data.npz --config camera --seed 42
python scripts/train_models.py --dataset /absolute/path/data.npz --config lidar --seed 42
python scripts/train_models.py --dataset /absolute/path/data.npz --config fusion --seed 42
```

The script uses a deterministic random train/validation split. It is a convenience baseline and does not implement the report's original 120-episode, 70/15/15 split. Save stdout, arguments, package versions and checkpoint hashes. For scientific evaluation, create and freeze an episode-level split before training.

## D. Evaluate

```bash
python scripts/evaluate_npz.py --help
```

Use held-out samples only. Report confusion counts as well as precision, recall, IoU and F1. State the threshold and the empty-union convention (the utility returns zero for precision/recall/IoU/F1 when their denominator is zero).

## E. ROS 2 integration (not yet end-to-end validated)

1. Use Ubuntu 22.04 and ROS 2 Humble.
2. Install dependencies and build the ament workspace as shown in the root README.
3. Supply a robot description, Gazebo world, camera and 2-D LiDAR plugins, ground-truth occupancy source and any custom message definitions required by your chosen interface.
4. Remap the sensor topics to `/camera/input` and `/lidar/input`, or update the relay nodes.
5. Verify message encoding, frame IDs, timestamps, QoS, sensor rates, grid orientation, origin, resolution and TF transforms.
6. Verify synchronisation against a measured timestamp tolerance. Do not assume the reconstructed default is the historical setting.
7. Verify that the selected camera-only, LiDAR-only or fusion configuration publishes exactly one active occupancy source to navigation/evaluation.
8. Record rosbag2, parameters, simulator seed, episode outcomes and machine/runtime information.
9. Run the full planned test cases and retain raw per-frame and per-episode outputs.
10. Regenerate all plots and aggregate metrics from raw outputs using versioned scripts.

## F. What is required to reproduce the report

At minimum: the original dataset or exact data-generation world and scripts; robot model and sensor plugins; ground-truth generation; original model definitions and checkpoints or training code; exact train/validation/test assignment; ROS 2 topic/message definitions (including `ObstacleArray.msg`); runtime parameters; random seeds; rosbag2 recordings; per-episode navigation outcomes; and raw timing/evaluation logs. Without these, the manuscript's reported numbers remain report-transcribed values, not independently reproducible results.

## Generate and train on the new procedural surrogate (engineering validation only)

Generate the full 120-episode / 72,000-sample procedural surrogate (not the thesis dataset):

```bash
python scripts/generate_synthetic_dataset.py --output data/procedural_surrogate_72k \
  --episodes 120 --frames-per-episode 600 --seed 232
```

Pack the manifest-defined, episode-disjoint splits into the single-NPZ format used by the trainer:

```bash
python scripts/pack_episode_shards.py --dataset-dir data/procedural_surrogate_72k \
  --split train --output data/train.npz
python scripts/pack_episode_shards.py --dataset-dir data/procedural_surrogate_72k \
  --split validation --output data/validation.npz
python scripts/pack_episode_shards.py --dataset-dir data/procedural_surrogate_72k \
  --split test --output data/test.npz
```

Train using the explicit episode-disjoint validation set (do not use the default random split for episode-based claims):

```bash
python scripts/train_models.py --dataset data/train.npz --validation-dataset data/validation.npz \
  --config fusion --epochs 10 --seed 232 --output models/procedural_surrogate
```

Run camera-only and LiDAR-only with the same train/validation NPZ files. Evaluate all three on the untouched `data/test.npz` and archive dataset/checkpoint hashes. These results are only software/pipeline experiments on the procedural surrogate; they are not direct reproductions of the thesis experiment.
