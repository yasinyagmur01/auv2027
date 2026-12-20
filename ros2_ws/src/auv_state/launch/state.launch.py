"""Durum kestirimi dugumleri.

    ros2 launch auv_state state.launch.py
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    varsayilan_tablo = os.path.join(
        get_package_share_directory('auv_state'), 'config', 'speed_table.csv')
    args = [
        DeclareLaunchArgument('speed_table_csv', default_value=varsayilan_tablo),
        DeclareLaunchArgument('rate_hz', default_value='10.0'),
    ]
    return LaunchDescription(args + [
        Node(package='auv_state', executable='vertical_node', name='vertical_state',
             output='screen',
             parameters=[{'rate_hz': LaunchConfiguration('rate_hz')}]),
        Node(package='auv_state', executable='dr_node', name='dead_reckoning',
             output='screen',
             parameters=[{'rate_hz': LaunchConfiguration('rate_hz'),
                          'speed_table_csv': LaunchConfiguration('speed_table_csv')}]),
    ])
