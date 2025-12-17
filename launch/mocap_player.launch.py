"""
Launch file for Walker Motion Capture Player

Launches:
1. robot_state_publisher - Publishes robot URDF
2. mocap_player_node - Plays back motion capture data (delayed 60 seconds)
3. rviz2 - Visualization
"""

import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, TimerAction
from launch.substitutions import Command, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    # Get package paths
    walker_description_pkg = FindPackageShare('walker_tienkung_ei_description')
    mocap_player_pkg = FindPackageShare('walker_mocap_player')

    # URDF file path
    urdf_path = PathJoinSubstitution([walker_description_pkg, 'urdf', 'walker_tienkung_ei.urdf'])

    # RViz config path
    rviz_config_path = PathJoinSubstitution([mocap_player_pkg, 'rviz', 'mocap_config.rviz'])

    # Declare launch arguments
    playback_rate_arg = DeclareLaunchArgument(
        'playback_rate',
        default_value='30.0',
        description='Playback rate in Hz'
    )

    loop_arg = DeclareLaunchArgument(
        'loop',
        default_value='true',
        description='Whether to loop playback'
    )

    # Robot description
    robot_description_content = ParameterValue(
        Command(['xacro ', urdf_path]),
        value_type=str
    )

    # Robot State Publisher node
    robot_state_publisher_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{
            'robot_description': robot_description_content,
        }],
        output='screen'
    )

    # Mocap Player node (delayed 60 seconds to allow other nodes to start)
    mocap_player_node = Node(
        package='walker_mocap_player',
        executable='mocap_player_node',
        name='mocap_player_node',
        parameters=[{
            'playback_rate': LaunchConfiguration('playback_rate'),
            'loop': LaunchConfiguration('loop'),
            'csv_file': 'Hand.csv',
        }],
        output='screen'
    )

    delayed_mocap_player = TimerAction(
        period=600.0,
        actions=[mocap_player_node]
    )

    # RViz node
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d', rviz_config_path],
        output='screen'
    )

    return LaunchDescription([
        playback_rate_arg,
        loop_arg,
        robot_state_publisher_node,
        delayed_mocap_player,
        rviz_node,
    ])

