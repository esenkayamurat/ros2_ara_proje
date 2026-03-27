"""
navigation.launch.py
────────────────────────────────────────────────────────────────────
İki modda çalışır:

  MOD 1 — slam:=true  (varsayılan)
    → SLAM Toolbox ile eş zamanlı harita oluşturur
    → Robot teleop ile gezdirilerek harita tamamlanır
    → Harita kaydedilir

  MOD 2 — slam:=false
    → Önceden kaydedilmiş haritayı yükler (map_server)
    → AMCL ile lokalizasyon yapar
    → Nav2 ile otonom navigasyon başlar

Kullanım:
  # SLAM modu (harita oluştur)
  ros2 launch robotnik_navigation navigation.launch.py slam:=true

  # Navigasyon modu (harita hazır)
  ros2 launch robotnik_navigation navigation.launch.py slam:=false map:=/path/to/map.yaml
"""

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, GroupAction
from launch.conditions import IfCondition, UnlessCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node, SetRemap


def generate_launch_description():

    # ── Paket dizinleri ────────────────────────────────────────────
    pkg_nav  = get_package_share_directory('robotnik_navigation')
    pkg_desc = get_package_share_directory('robotnik_description')
    nav2_bringup_dir = get_package_share_directory('nav2_bringup')

    # ── Dosya yolları ──────────────────────────────────────────────
    nav2_params_file = os.path.join(pkg_nav, 'config', 'nav2_params.yaml')
    slam_params_file = os.path.join(pkg_nav, 'config', 'slam_params.yaml')
    rviz_nav_cfg     = os.path.join(pkg_nav, 'rviz',   'nav2_view.rviz')

    # ── Launch argümanları ─────────────────────────────────────────
    declare_slam = DeclareLaunchArgument(
        'slam', default_value='true',
        description='true: SLAM ile harita oluştur | false: hazır harita kullan'
    )
    declare_map = DeclareLaunchArgument(
        'map', default_value='',
        description='Hazır harita dosyası yolu (.yaml) — slam:=false ile kullan'
    )
    declare_use_sim_time = DeclareLaunchArgument(
        'use_sim_time', default_value='true',
        description='Simülasyon saati kullan'
    )
    declare_use_rviz = DeclareLaunchArgument(
        'use_rviz', default_value='true',
        description='RViz2 aç'
    )

    slam         = LaunchConfiguration('slam')
    map_yaml     = LaunchConfiguration('map')
    use_sim_time = LaunchConfiguration('use_sim_time')
    use_rviz     = LaunchConfiguration('use_rviz')

    # ── MOD 1: SLAM Toolbox ───────────────────────────────────────
    slam_toolbox = Node(
        condition=IfCondition(slam),
        package='slam_toolbox',
        executable='async_slam_toolbox_node',
        name='slam_toolbox',
        output='screen',
        parameters=[
            slam_params_file,
            {'use_sim_time': use_sim_time}
        ],
    )

    # ── MOD 2: Map Server + AMCL ─────────────────────────────────
    map_server = Node(
        condition=UnlessCondition(slam),
        package='nav2_map_server',
        executable='map_server',
        name='map_server',
        output='screen',
        parameters=[
            nav2_params_file,
            {'yaml_filename': map_yaml,
             'use_sim_time': use_sim_time}
        ],
    )

    amcl = Node(
        condition=UnlessCondition(slam),
        package='nav2_amcl',
        executable='amcl',
        name='amcl',
        output='screen',
        parameters=[nav2_params_file],
    )

    # ── Nav2 Lifecycle Manager (Lokalizasyon) ─────────────────────
    lifecycle_manager_localization = Node(
        condition=UnlessCondition(slam),
        package='nav2_lifecycle_manager',
        executable='lifecycle_manager',
        name='lifecycle_manager_localization',
        output='screen',
        parameters=[{
            'use_sim_time': use_sim_time,
            'autostart': True,
            'node_names': ['map_server', 'amcl']
        }],
    )

    # ── Nav2 Core (Planner + Controller + BT) ────────────────────
    nav2_bringup = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(nav2_bringup_dir, 'launch', 'navigation_launch.py')
        ),
        launch_arguments={
            'use_sim_time': use_sim_time,
            'params_file': nav2_params_file,
            'autostart': 'true',
        }.items(),
    )

    # ── RViz2 (Nav2 görselleştirme) ───────────────────────────────
    rviz = Node(
        condition=IfCondition(use_rviz),
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        output='screen',
        arguments=['-d', rviz_nav_cfg],
        parameters=[{'use_sim_time': use_sim_time}],
    )

    return LaunchDescription([
        declare_slam,
        declare_map,
        declare_use_sim_time,
        declare_use_rviz,

        # SLAM veya lokalizasyon
        slam_toolbox,
        map_server,
        amcl,
        lifecycle_manager_localization,

        # Nav2 planner + controller
        nav2_bringup,

        # Görselleştirme
        rviz,
    ])