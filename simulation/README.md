# Gazebo Classic simulation assets

This directory contains a **new reconstruction fixture**, not the historical Gazebo world or robot used for the manuscript results.

## Contents

- `gazebo_classic/worlds/indoor_fusion.world`: bounded 10 m × 10 m indoor test arena with static obstacles.
- `gazebo_classic/models/fusion_robot/model.sdf`: minimal differential-drive robot with a 640×480 RGB camera (30 Hz) and 360-ray planar LiDAR (20 Hz, 5 m max range).

## ROS 2 Humble + Gazebo Classic 11

Install the ROS/Gazebo Classic integration packages on Ubuntu 22.04:

```bash
sudo apt install ros-humble-gazebo-ros-pkgs ros-humble-gazebo-plugins \
  ros-humble-gazebo-ros2-control ros-humble-cv-bridge
```

In terminal 1, expose the model path and start the world:

```bash
cd <repository-root>
source /opt/ros/humble/setup.bash
export GAZEBO_MODEL_PATH="$PWD/simulation/gazebo_classic/models:${GAZEBO_MODEL_PATH}"
ros2 launch gazebo_ros gazebo.launch.py \
  world:="$PWD/simulation/gazebo_classic/worlds/indoor_fusion.world"
```

Check the actual sensor topics before wiring the perception graph:

```bash
ros2 topic list
ros2 topic hz /camera/rgb/image_raw
ros2 topic hz /lidar/scan
ros2 topic echo /odom --once
```

Topic names can vary with the installed `gazebo_ros_pkgs` plugin version; use `ros2 topic list` as the source of truth and remap into the package's configured input topics. The SDF plugin compatibility and TF tree have **not** been runtime-verified in this build environment. A Gazebo launch is not considered validated until the above topics, message rates, frames and `/cmd_vel` actuation have been checked and logs archived.

The robot model is intentionally minimal and is not a certified or physically accurate platform model. It is suitable as an initial simulation fixture only. It does not reproduce an unavailable original robot description.
