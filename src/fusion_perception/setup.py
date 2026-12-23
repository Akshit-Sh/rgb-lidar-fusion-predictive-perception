from setuptools import setup, find_packages
from glob import glob
import os
package_name='fusion_perception'
setup(name=package_name, version='1.0.0', packages=find_packages(exclude=['test']),
 data_files=[('share/ament_index/resource_index/packages',['resource/'+package_name]),
 ('share/'+package_name,['package.xml']),
 (os.path.join('share',package_name,'launch'),glob('launch/*.launch.py')),
 (os.path.join('share',package_name,'config'),glob('config/*.yaml'))],
 install_requires=['setuptools','numpy','PyYAML','torch','opencv-python','scipy>=1.8'], zip_safe=True,
 maintainer='MCSP-232 project maintainer', maintainer_email='maintainer@example.invalid',
 description='Reconstructed RGB-LiDAR fusion perception system', license='Apache-2.0',
 entry_points={'console_scripts':[
 'camera_node=fusion_perception.ros_nodes:camera_main',
 'lidar_node=fusion_perception.ros_nodes:lidar_main',
 'sensor_sync_node=fusion_perception.ros_nodes:sync_main',
 'camera_ai_node=fusion_perception.ros_nodes:camera_ai_main',
 'lidar_ai_node=fusion_perception.ros_nodes:lidar_ai_main',
 'fusion_node=fusion_perception.ros_nodes:fusion_main',
 'prediction_node=fusion_perception.ros_nodes:prediction_main',
 'navigation_node=fusion_perception.ros_nodes:navigation_main',
 'evaluation_node=fusion_perception.ros_nodes:evaluation_main',
 'obstacle_array_node=fusion_perception.ros_nodes:obstacle_array_main']})