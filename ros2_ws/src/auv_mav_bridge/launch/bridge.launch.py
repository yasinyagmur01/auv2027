"""auv_mav_bridge'i tek basina baslatir.

    ros2 launch auv_mav_bridge bridge.launch.py
    ros2 launch auv_mav_bridge bridge.launch.py connection_url:=tcp:192.168.3.30:5760
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    args = [
        # mavlink-router'in ROS ucu. Router FC'ye 192.168.2.20 uzerinden ulasir.
        DeclareLaunchArgument('connection_url', default_value='udpout:127.0.0.1:14551'),
        DeclareLaunchArgument('target_system', default_value='1'),
        DeclareLaunchArgument('manual_rate_hz', default_value='10.0'),
        # Havuz tatli su; deniz icin 1024.0
        DeclareLaunchArgument('water_density_kgm3', default_value='997.0'),
        # Bosta FC'ye yazma: QGC ile ayni anda calisilabilsin diye. ARM'li iken
        # bu ayardan bagimsiz olarak her zaman yazilir.
        DeclareLaunchArgument('write_when_idle', default_value='false'),
    ]
    node = Node(
        package='auv_mav_bridge',
        executable='bridge_node',
        name='mav_bridge',
        output='screen',
        parameters=[{
            'connection_url': LaunchConfiguration('connection_url'),
            'target_system': LaunchConfiguration('target_system'),
            'manual_rate_hz': LaunchConfiguration('manual_rate_hz'),
            'water_density_kgm3': LaunchConfiguration('water_density_kgm3'),
            'write_when_idle': LaunchConfiguration('write_when_idle'),
        }],
    )
    return LaunchDescription(args + [node])
