import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, AppendEnvironmentVariable
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node

def generate_launch_description():
    bugbot_sim_dir = get_package_share_directory('bugbot_sim')
    bringup_gazebo_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(bugbot_sim_dir, 'launch', 'bringup_gazebo.launch.py')
        )
    )

    models_dir = os.path.expanduser('~/my_car_ws/building_editor_models')
    set_model_path = AppendEnvironmentVariable(
        'GAZEBO_MODEL_PATH', models_dir
    )

    # 指向 U-shape 模型的路径
    u_shape_sdf_path = os.path.join(models_dir, 'U-shape-model', 'model.sdf')
    spawn_wall = Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=[
            '-entity', 'u_shape_wall',
            '-file', u_shape_sdf_path,
            # 修改出生坐标，确保把小车包围在 U 型内部
            '-x', '0.0', 
            '-y', '0.0',
            '-z', '0.0'
        ],
        output='screen'
    )

    whisker_controller_node = Node(
        package='bugbot_nav',
        executable='whisker_controller',
        name='whisker_controller',
        output='screen'
    )

    return LaunchDescription([
        set_model_path,
        bringup_gazebo_launch,
        spawn_wall,
        whisker_controller_node
    ])