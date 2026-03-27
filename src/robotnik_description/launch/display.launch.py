"""
display.launch.py
─────────────────
Robotu RViz2'de görüntüler.

Başlatılan node'lar:
  1. robot_state_publisher  → XACRO'yu URDF'e çevirir, /robot_description yayınlar
  2. joint_state_publisher_gui → eklemler için kaydırmalı GUI açar
  3. rviz2                  → 3D görselleştirme

Kullanım:
  ros2 launch robotnik_description display.launch.py
"""

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():

    # Paketin install dizinini bul
    pkg_share = get_package_share_directory('robotnik_description')

    # Dosya yolları
    xacro_file   = os.path.join(pkg_share, 'urdf', 'robotnik_mecanum.xacro')
    rviz_config  = os.path.join(pkg_share, 'rviz', 'robot_view.rviz')

    # ── Launch Argümanları ──────────────────────────────────────────────────
    declare_use_sim_time = DeclareLaunchArgument(
        name='use_sim_time',
        default_value='false',
        description='Simülasyon saati kullan (Gazebo ile çalışırken true yap)'
    )

    declare_rviz_config = DeclareLaunchArgument(
        name='rviz_config',
        default_value=rviz_config,
        description='RViz2 konfigürasyon dosyası yolu'
    )

    use_sim_time = LaunchConfiguration('use_sim_time')

    # ── XACRO → URDF dönüşümü ──────────────────────────────────────────────
    # Command() sayesinde launch sırasında xacro çalıştırılır,
    # çıktı robot_description parametresi olarak node'a iletilir.
    robot_description_content = ParameterValue(
        Command(['xacro ', xacro_file]),
        value_type=str
    )

    robot_description_param = {
        'robot_description': robot_description_content,
        'use_sim_time': use_sim_time
    }

    # ── Node Tanımları ─────────────────────────────────────────────────────

    # 1) robot_state_publisher
    #    TF ağacını yayınlar: base_footprint → base_link → wheel_link'ler ...
    robot_state_publisher_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        output='screen',
        parameters=[robot_description_param]
    )

    # 2) joint_state_publisher_gui
    #    Tekerlekleri manuel döndürebileceğin slider GUI'si açar.
    #    Gazebo ile çalışırken bu node'u kapatacağız (Gazebo kendi yayınlar).
    joint_state_publisher_gui_node = Node(
        package='joint_state_publisher_gui',
        executable='joint_state_publisher_gui',
        name='joint_state_publisher_gui',
        output='screen',
        parameters=[{'use_sim_time': use_sim_time}]
    )

    # 3) rviz2
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        output='screen',
        arguments=['-d', LaunchConfiguration('rviz_config')]
    )

    # ── LaunchDescription ──────────────────────────────────────────────────
    return LaunchDescription([
        declare_use_sim_time,
        declare_rviz_config,
        robot_state_publisher_node,
        joint_state_publisher_gui_node,
        rviz_node,
    ])