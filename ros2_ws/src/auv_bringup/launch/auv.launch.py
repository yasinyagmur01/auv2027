"""Butun yigin.

    ros2 launch auv_bringup auv.launch.py
    ros2 launch auv_bringup auv.launch.py mission:=hareket_kabiliyeti

Baslattiklari:
    auv_mav_bridge/bridge_node   FC ile tek gecis noktasi
    auv_state/vertical_node      dikey durum
    auv_state/dr_node            dead reckoning ve seyir izi
    auv_mission/mission_node     gorev FSM'i (gorev KENDILIGINDEN BASLAMAZ)

auv_control/hold_node BU YIGINDA YOKTUR: gorev dugumu ayni denetleyicileri
kutuphane olarak kullanir, ikisi birden kosarsa coklayici tek kazanan secer ve
biri digerini ezer. Oto Kerteriz / Oto Irtifa gosterimi icin ayri:
    ros2 launch auv_control hold.launch.py mode:=both
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def _kur(context, *args, **kwargs):
    gorev = LaunchConfiguration('mission').perform(context)
    gorev_yolu = ''
    if gorev:
        gorev_yolu = os.path.join(
            get_package_share_directory('auv_mission'), 'missions', gorev + '.yaml')
        if not os.path.isfile(gorev_yolu):
            raise RuntimeError('gorev dosyasi yok: %s' % gorev_yolu)

    hiz_tablosu = os.path.join(
        get_package_share_directory('auv_state'), 'config', 'speed_table.csv')
    rate = LaunchConfiguration('rate_hz')

    return [
        Node(package='auv_mav_bridge', executable='bridge_node', name='mav_bridge',
             output='screen', respawn=True, respawn_delay=2.0,
             parameters=[{
                 'connection_url': LaunchConfiguration('connection_url'),
                 'water_density_kgm3': LaunchConfiguration('water_density_kgm3'),
             }]),
        Node(package='auv_state', executable='vertical_node', name='vertical_state',
             output='screen', respawn=True, respawn_delay=2.0,
             parameters=[{'rate_hz': rate}]),
        Node(package='auv_state', executable='dr_node', name='dead_reckoning',
             output='screen', respawn=True, respawn_delay=2.0,
             parameters=[{'rate_hz': rate, 'speed_table_csv': hiz_tablosu}]),
        Node(package='auv_mission', executable='mission_node', name='mission',
             output='screen', respawn=True, respawn_delay=2.0,
             parameters=[{'rate_hz': rate,
                          'mission_file': gorev_yolu,
                          # Gorev HICBIR ZAMAN kendiliginden baslamaz. Sartname
                          # 7.3.1: baslatma butonuna hakem basar.
                          'autostart': False}]),
        # Her kosu kendiliginden kaydedilir. Havuzda elle baslatilacak bir sey
        # olmamali: unutulan kayit, olmayan kayittir. kayit:=false ile kapanir.
        Node(package='auv_bringup', executable='kayit_node', name='kayit',
             output='screen', respawn=True, respawn_delay=2.0,
             condition=IfCondition(LaunchConfiguration('kayit')),
             parameters=[{'rate_hz': rate,
                          'etiket': LaunchConfiguration('kayit_etiketi'),
                          'havuz_derinligi_m': LaunchConfiguration('havuz_derinligi_m'),
                          'su_yogunlugu_kgm3': LaunchConfiguration('water_density_kgm3')}]),
    ]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('mission', default_value='hareket_kabiliyeti',
                              description='missions/ altindaki dosya adi, uzantisiz'),
        DeclareLaunchArgument('connection_url', default_value='udpout:127.0.0.1:14551'),
        DeclareLaunchArgument('water_density_kgm3', default_value='997.0',
                              description='havuz tatli su 997, deniz 1024'),
        DeclareLaunchArgument('rate_hz', default_value='10.0'),
        DeclareLaunchArgument('kayit', default_value='true',
                              description='saha kosusunu auv_sim bicimiyle kaydet'),
        DeclareLaunchArgument('kayit_etiketi', default_value='',
                              description='kayit klasor adina eklenir, orn. havuz1'),
        DeclareLaunchArgument('havuz_derinligi_m', default_value='0.0',
                              description='0 = bilinmiyor; meta.json flat_depth'),
        OpaqueFunction(function=_kur),
    ])
