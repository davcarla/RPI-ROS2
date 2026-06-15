import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    pkg_share = get_package_share_directory('smartcar_driver')
    default_params = os.path.join(pkg_share, 'config', 'motor_driver.yaml')

    params_file = LaunchConfiguration('params_file')

    return LaunchDescription([
        DeclareLaunchArgument(
            'params_file',
            default_value=default_params,
            description='Path to the motor_driver parameter YAML file.',
        ),
        Node(
            package='smartcar_driver',
            executable='motor_driver',
            name='motor_driver',
            output='screen',
            parameters=[params_file],
        ),
    ])
