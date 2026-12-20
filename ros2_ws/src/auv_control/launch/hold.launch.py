"""Oto Kerteriz / Oto Irtifa gosterimi (sartname 2.4.3.1 videosu).

    ros2 launch auv_control hold.launch.py mode:=heading
    ros2 launch auv_control hold.launch.py mode:=both target:=1.5

DIKKAT: gorev dugumu ile ayni anda calistirilmaz.
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    args = [
        DeclareLaunchArgument('mode', default_value='heading',
                              description='heading | altitude | both'),
        DeclareLaunchArgument('target', default_value='1.0',
                              description='irtifa hedefi, metre'),
        DeclareLaunchArgument('heading_target_deg', default_value='-1.0',
                              description='negatif: ilk gecerli yaw yakalanir'),
    ]
    return LaunchDescription(args + [
        Node(package='auv_control', executable='hold_node', name='hold_node',
             output='screen',
             parameters=[{
                 'mode': LaunchConfiguration('mode'),
                 'altitude_target_m': LaunchConfiguration('target'),
                 'heading_target_deg': LaunchConfiguration('heading_target_deg'),
             }]),
    ])
