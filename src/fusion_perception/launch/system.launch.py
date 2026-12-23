from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    # Gazebo world, robot model and sensor plugins are external prerequisites.
    return LaunchDescription([
      Node(package='fusion_perception',executable=n,name=n,output='screen')
      for n in ['camera_node','lidar_node','sensor_sync_node','camera_ai_node',
                'lidar_ai_node','fusion_node','prediction_node','navigation_node','evaluation_node','obstacle_array_node']
    ])
