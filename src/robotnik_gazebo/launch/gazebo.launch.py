"""
gazebo.launch.py
────────────────────────────────────────────────────────────────────
Tek komutla başlayan tam simülasyon:

  1. Gazebo Harmonic  → indoor_nav.world yükler
  2. robot_state_publisher → XACRO → URDF + TF yayını
  3. spawn_robot → xacro→urdf→sdf + gz service ile otomatik spawn
  4. ros_gz_bridge    → Gazebo ↔ ROS2 topic köprüsü
  5. rviz2            → Görselleştirme

Kullanım:
  ros2 launch robotnik_gazebo gazebo.launch.py
  ros2 launch robotnik_gazebo gazebo.launch.py use_rviz:=false
"""

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    TimerAction,
    ExecuteProcess,
)
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():

    # ── Paket dizinleri ────────────────────────────────────────────
    pkg_gazebo     = get_package_share_directory('robotnik_gazebo')
    pkg_desc       = get_package_share_directory('robotnik_description')
    pkg_ros_gz_sim = get_package_share_directory('ros_gz_sim')

    # ── Dosya yolları ──────────────────────────────────────────────
    xacro_file = os.path.join(pkg_desc,   'urdf',   'robotnik_mecanum.xacro')
    world_file = os.path.join(pkg_gazebo, 'worlds', 'indoor_nav.world')
    bridge_cfg = os.path.join(pkg_gazebo, 'config', 'ros_gz_bridge.yaml')
    rviz_cfg   = os.path.join(pkg_desc,   'rviz',   'robot_view.rviz')
    urdf_file  = '/tmp/robotnik_mecanum.urdf'
    sdf_file   = '/tmp/robotnik_mecanum.sdf'

    # ── Launch argümanları ─────────────────────────────────────────
    declare_use_sim_time = DeclareLaunchArgument(
        'use_sim_time', default_value='true',
        description='Gazebo simülasyon saatini kullan'
    )
    declare_use_rviz = DeclareLaunchArgument(
        'use_rviz', default_value='true',
        description='RViz2 aç'
    )

    use_sim_time = LaunchConfiguration('use_sim_time')
    use_rviz     = LaunchConfiguration('use_rviz')

    # ── XACRO → URDF (robot_state_publisher için) ─────────────────
    robot_description_content = ParameterValue(
        Command(['xacro ', xacro_file]),
        value_type=str
    )
    robot_description_param = {
        'robot_description': robot_description_content,
        'use_sim_time': use_sim_time,
    }

    # ── 1) Gazebo Harmonic ─────────────────────────────────────────
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_ros_gz_sim, 'launch', 'gz_sim.launch.py')
        ),
        launch_arguments={
            'gz_args': ['-r ', world_file],
            'on_exit_shutdown': 'true',
        }.items(),
    )

    # ── 2) robot_state_publisher ───────────────────────────────────
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        output='screen',
        parameters=[robot_description_param],
    )

    # ── 3) Otomatik spawn ─────────────────────────────────────────
    # bash -c ile tek satırda:
    #   a) xacro → urdf
    #   b) gz sdf → sdf
    #   c) gz service ile Gazebo'ya spawn
    # Gazebo'nun hazır olması için 8 saniye bekliyoruz
    spawn_robot = TimerAction(
        period=8.0,
        actions=[
            ExecuteProcess(
                cmd=[
                    'bash', '-c',
                    (
                        f'xacro {xacro_file} > {urdf_file} && '
                        f'gz sdf -p {urdf_file} > {sdf_file} && '
                        'gz service -s /world/indoor_nav/create '
                        '--reqtype gz.msgs.EntityFactory '
                        '--reptype gz.msgs.Boolean '
                        '--timeout 10000 '
                        '--req "'
                        f'sdf_filename: \\"{sdf_file}\\", '
                        'name: \\"robotnik_mecanum\\", '
                        'pose: {position: {x: -3.5, y: -3.5, z: 0.3}}'
                        '"'
                    ),
                ],
                output='screen',
                name='spawn_robot',
            )
        ],
    )

    # ── 4) ROS-GZ Bridge ──────────────────────────────────────────
    ros_gz_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='ros_gz_bridge',
        output='screen',
        parameters=[{
            'config_file': bridge_cfg,
            'use_sim_time': use_sim_time,
        }],
    )

    # ── 5) RViz2 ──────────────────────────────────────────────────
    rviz = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        output='screen',
        arguments=['-d', rviz_cfg],
        parameters=[{'use_sim_time': use_sim_time}],
        condition=IfCondition(use_rviz),
    )

    return LaunchDescription([
        declare_use_sim_time,
        declare_use_rviz,
        gazebo,
        robot_state_publisher,
        spawn_robot,
        ros_gz_bridge,
        rviz,
    ])