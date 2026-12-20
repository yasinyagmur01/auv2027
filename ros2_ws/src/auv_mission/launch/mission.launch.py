"""Gorev dugumu.

    ros2 launch auv_mission mission.launch.py mission:=hareket_kabiliyeti
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def _kur(context, *args, **kwargs):
    ad = LaunchConfiguration('mission').perform(context)
    yol = os.path.join(get_package_share_directory('auv_mission'),
                       'missions', ad + '.yaml')
    return [Node(package='auv_mission', executable='mission_node', name='mission',
                 output='screen',
                 parameters=[{'mission_file': yol,
                              'autostart': False}])]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('mission', default_value='hareket_kabiliyeti'),
        OpaqueFunction(function=_kur),
    ])
