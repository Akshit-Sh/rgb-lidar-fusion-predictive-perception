
from collections import deque

import numpy as np

try:
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import Image, LaserScan
    from nav_msgs.msg import OccupancyGrid
    from obstacle_msgs.msg import ObstacleArray, Obstacle
    from geometry_msgs.msg import Twist
    from cv_bridge import CvBridge
    import torch

    from .models import CameraCNN, LidarCNN, FusionModel
    from .preprocess import preprocess_camera, preprocess_lidar

    ROS = True
except ImportError:
    ROS = False


def require_ros():
    if not ROS:
        raise RuntimeError(
            "Source ROS 2 Humble and install ROS dependencies first"
        )


if ROS:

    class Base(Node):
        def __init__(self, name):
            super().__init__(name)
            self.bridge = CvBridge()

        def grid(self, pub, a, stamp=None):
            m = OccupancyGrid()
            m.header.stamp = stamp or self.get_clock().now().to_msg()
            m.header.frame_id = 'base_link'
            m.info.resolution = 0.25
            m.info.width = 20
            m.info.height = 20
            m.info.origin.position.x = -2.5
            m.info.origin.position.y = -2.5
            m.data = np.rint(
                np.clip(np.asarray(a).reshape(400), 0, 1) * 100
            ).astype(np.int8).tolist()
            pub.publish(m)


    class Camera(Base):
        def __init__(self):
            super().__init__('camera_node')
            self.pub = self.create_publisher(
                Image, '/camera/image_raw', 10
            )
            self.sub = self.create_subscription(
                Image, '/camera/input', self.cb,
                qos_profile_sensor_data
            )

        def cb(self, m):
            self.pub.publish(m)


    class Lidar(Base):
        def __init__(self):
            super().__init__('lidar_node')
            self.pub = self.create_publisher(
                LaserScan, '/scan', 10
            )
            self.sub = self.create_subscription(
                LaserScan, '/lidar/input', self.cb,
                qos_profile_sensor_data
            )

        def cb(self, m):
            self.pub.publish(m)


    class Sync(Base):
        def __init__(self):
            super().__init__('sensor_sync_node')
            self.declare_parameter('tolerance_sec', 0.05)

            self.images = deque(maxlen=30)
            self.scans = deque(maxlen=30)

            self.pi = self.create_publisher(
                Image, '/sync/image', 10
            )
            self.ps = self.create_publisher(
                LaserScan, '/sync/scan', 10
            )

            self.create_subscription(
                Image, '/camera/image_raw',
                self.icb, qos_profile_sensor_data
            )
            self.create_subscription(
                LaserScan, '/scan',
                self.scb, qos_profile_sensor_data
            )

        @staticmethod
        def stamp(msg):
            return (
                msg.header.stamp.sec
                + msg.header.stamp.nanosec * 1e-9
            )

        def icb(self, msg):
            self.images.append(msg)
            self.sync()

        def scb(self, msg):
            self.scans.append(msg)
            self.sync()

        def sync(self):
            tolerance = float(
                self.get_parameter('tolerance_sec').value
            )

            while self.images and self.scans:
                best = None

                for i, image in enumerate(self.images):
                    ti = self.stamp(image)

                    for j, scan in enumerate(self.scans):
                        ts = self.stamp(scan)
                        difference = abs(ti - ts)

                        if best is None or difference < best[0]:
                            best = (difference, i, j)

                difference, i, j = best

                if difference <= tolerance:
                    image = self.images[i]
                    scan = self.scans[j]

                    self.pi.publish(image)
                    self.ps.publish(scan)

                    for _ in range(i + 1):
                        self.images.popleft()

                    for _ in range(j + 1):
                        self.scans.popleft()

                else:
                    oldest_image = self.stamp(self.images[0])
                    oldest_scan = self.stamp(self.scans[0])

                    newest_image = self.stamp(self.images[-1])
                    newest_scan = self.stamp(self.scans[-1])

                    if oldest_image < newest_scan - tolerance:
                        self.images.popleft()
                    elif oldest_scan < newest_image - tolerance:
                        self.scans.popleft()
                    else:
                        break


    class CameraAI(Base):
        def __init__(self):
            super().__init__('camera_ai_node')
            self.model = CameraCNN().eval()
            self.declare_parameter('checkpoint', '')
            p = self.get_parameter('checkpoint').value

            if p:
                self.model.load_state_dict(
                    torch.load(p, map_location='cpu', weights_only=True)
                )

            self.pub = self.create_publisher(
                OccupancyGrid, '/perception/camera_occupancy', 10
            )
            self.create_subscription(
                Image, '/sync/image', self.cb, 10
            )

        def cb(self, m):
            try:
                im = self.bridge.imgmsg_to_cv2(
                    m, desired_encoding='rgb8'
                )
                with torch.no_grad():
                    _, o = self.model(preprocess_camera(im))
                self.grid(self.pub, o[0].numpy(), m.header.stamp)
            except Exception as e:
                self.get_logger().error(
                    f'camera inference error: {e}'
                )


    class LidarAI(Base):
        def __init__(self):
            super().__init__('lidar_ai_node')
            self.model = LidarCNN().eval()
            self.declare_parameter('checkpoint', '')
            p = self.get_parameter('checkpoint').value

            if p:
                self.model.load_state_dict(
                    torch.load(p, map_location='cpu', weights_only=True)
                )

            self.pub = self.create_publisher(
                OccupancyGrid, '/perception/lidar_occupancy', 10
            )
            self.create_subscription(
                LaserScan, '/sync/scan', self.cb, 10
            )

        def cb(self, m):
            try:
                with torch.no_grad():
                    _, o = self.model(
                        preprocess_lidar(
                            m.ranges, m.range_min, m.range_max
                        )
                    )
                self.grid(self.pub, o[0].numpy())
            except Exception as e:
                self.get_logger().error(
                    f'lidar inference error: {e}'
                )


    class Fusion(Base):
        """Fuse camera and LiDAR features from timestamp-matched inputs."""

        def __init__(self):
            super().__init__('fusion_node')

            self.cm = CameraCNN().eval()
            self.lm = LidarCNN().eval()
            self.fm = FusionModel().eval()

            for model, param in [
                (self.cm, 'camera_checkpoint'),
                (self.lm, 'lidar_checkpoint'),
                (self.fm, 'fusion_checkpoint')
            ]:
                self.declare_parameter(param, '')
                checkpoint = self.get_parameter(param).value

                if checkpoint:
                    model.load_state_dict(
                        torch.load(
                            checkpoint,
                            map_location='cpu',
                            weights_only=True
                        )
                    )

            self.declare_parameter('tolerance_sec', 0.05)
            self.images = deque(maxlen=30)
            self.scans = deque(maxlen=30)

            self.pub = self.create_publisher(
                OccupancyGrid, '/perception/occupancy', 10
            )

            self.create_subscription(
                Image, '/sync/image', self.icb, 10
            )
            self.create_subscription(
                LaserScan, '/sync/scan', self.scb, 10
            )

        @staticmethod
        def stamp(msg):
            return (
                msg.header.stamp.sec
                + msg.header.stamp.nanosec * 1e-9
            )

        def icb(self, msg):
            self.images.append(msg)
            self.match_and_fuse()

        def scb(self, msg):
            self.scans.append(msg)
            self.match_and_fuse()

        def match_and_fuse(self):
            tolerance = float(
                self.get_parameter('tolerance_sec').value
            )

            while self.images and self.scans:
                best = None

                for i, image in enumerate(self.images):
                    ti = self.stamp(image)

                    for j, scan in enumerate(self.scans):
                        difference = abs(ti - self.stamp(scan))

                        if best is None or difference < best[0]:
                            best = (difference, i, j)

                difference, i, j = best

                if difference <= tolerance:
                    image = self.images[i]
                    scan = self.scans[j]

                    for _ in range(i + 1):
                        self.images.popleft()

                    for _ in range(j + 1):
                        self.scans.popleft()

                    self.fuse_pair(image, scan)

                else:
                    oldest_image = self.stamp(self.images[0])
                    oldest_scan = self.stamp(self.scans[0])
                    newest_image = self.stamp(self.images[-1])
                    newest_scan = self.stamp(self.scans[-1])

                    if oldest_image < newest_scan - tolerance:
                        self.images.popleft()
                    elif oldest_scan < newest_image - tolerance:
                        self.scans.popleft()
                    else:
                        break

        def fuse_pair(self, image, scan):
            try:
                rgb = self.bridge.imgmsg_to_cv2(
                    image, desired_encoding='rgb8'
                )

                with torch.no_grad():
                    camera_features, _ = self.cm(
                        preprocess_camera(rgb)
                    )

                    lidar_features, _ = self.lm(
                        preprocess_lidar(
                            scan.ranges,
                            scan.range_min,
                            scan.range_max
                        )
                    )

                    output = self.fm(
                        camera_features, lidar_features
                    )

                self.grid(
                    self.pub,
                    output[0].numpy(),
                    image.header.stamp
                )

            except Exception as e:
                self.get_logger().error(
                    f'fusion inference error: {e}'
                )


    class Prediction(Base):
        def __init__(self):
            super().__init__('prediction_node')
            from .prediction import ConstantVelocityGridPredictor

            self.pred = ConstantVelocityGridPredictor()
            self.prev = None
            self.pub = self.create_publisher(
                OccupancyGrid, '/prediction/occupancy', 10
            )
            self.create_subscription(
                OccupancyGrid, '/perception/occupancy', self.cb, 10
            )

        def cb(self, m):
            g = np.asarray(
                m.data, dtype=np.float32
            ).reshape(20, 20) / 100.

            if self.prev is not None:
                self.grid(
                    self.pub,
                    self.pred.predict(self.prev, g),
                    m.header.stamp
                )
            self.prev = g


    class Navigation(Base):
        def __init__(self):
            super().__init__('navigation_node')

            self.declare_parameter('obstacle_threshold', 65)
            self.declare_parameter('forward_speed', 0.2)
            self.declare_parameter('turn_speed', 0.6)

            self.pub = self.create_publisher(Twist, '/cmd_vel', 10)
            self.create_subscription(
                OccupancyGrid, '/perception/occupancy', self.cb, 10
            )

        def cb(self, m):
            g = np.asarray(
                m.data, dtype=np.int16
            ).reshape(m.info.height, m.info.width)

            blocked = np.any(g[8:12, 12:18] >= int(
                self.get_parameter('obstacle_threshold').value
            ))

            c = Twist()
            if blocked:
                c.angular.z = float(
                    self.get_parameter('turn_speed').value
                )
            else:
                c.linear.x = float(
                    self.get_parameter('forward_speed').value
                )

            self.pub.publish(c)


    class ObstacleArrayAdapter(Base):
        """Publish obstacle messages from the occupancy grid."""

        def __init__(self):
            super().__init__('obstacle_array_adapter_node')
            self.pub = self.create_publisher(
                ObstacleArray, '/perception/obstacles', 10
            )
            self.create_subscription(
                OccupancyGrid, '/perception/occupancy', self.cb, 10
            )

        def cb(self, m):
            from scipy.ndimage import label

            grid = np.asarray(
                m.data, dtype=np.int16
            ).reshape(m.info.height, m.info.width)

            mask = grid >= 65
            labels, count = label(mask)

            out = ObstacleArray()
            out.header = m.header
            out.occupancy_grid = m

            for index in range(1, count + 1):
                ys, xs = np.where(labels == index)

                if len(xs) == 0:
                    continue

                obstacle = Obstacle()
                obstacle.id = int(index)

                obstacle.center.x = float(
                    m.info.origin.position.x
                    + (xs.mean() + 0.5) * m.info.resolution
                )
                obstacle.center.y = float(
                    m.info.origin.position.y
                    + (ys.mean() + 0.5) * m.info.resolution
                )
                obstacle.center.z = 0.0

                width = (
                    (xs.max() - xs.min() + 1) * m.info.resolution
                )
                height = (
                    (ys.max() - ys.min() + 1) * m.info.resolution
                )

                obstacle.radius = float(
                    0.5 * np.sqrt(width**2 + height**2)
                )
                obstacle.confidence = float(
                    np.clip(grid[labels == index].mean() / 100.0, 0, 1)
                )

                out.obstacles.append(obstacle)

            self.pub.publish(out)


def spin(cls):
    require_ros()
    rclpy.init()
    node = cls()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


def camera_main():
    spin(Camera)


def lidar_main():
    spin(Lidar)


def sync_main():
    spin(Sync)


def camera_ai_main():
    spin(CameraAI)


def lidar_ai_main():
    spin(LidarAI)


def fusion_main():
    spin(Fusion)


def prediction_main():
    spin(Prediction)


def navigation_main():
    spin(Navigation)


def obstacle_array_main():
    spin(ObstacleArrayAdapter)


def evaluation_main():
    from .evaluation import main
    main()
