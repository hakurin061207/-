import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, AppendEnvironmentVariable
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node

def generate_launch_description():
    # 1. 获取基础启动文件路径 (小车+Gazebo基础环境)
    bugbot_sim_dir = get_package_share_directory('bugbot_sim')
    bringup_gazebo_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(bugbot_sim_dir, 'launch', 'bringup_gazebo.launch.py')
        )
    )

    # 2. 设置 GAZEBO_MODEL_PATH 环境变量
    # 这样 Gazebo 才能正确找到墙壁模型内部引用的材质或依赖
    models_dir = os.path.expanduser('~/my_car_ws/building_editor_models')
    set_model_path = AppendEnvironmentVariable(
        'GAZEBO_MODEL_PATH', models_dir
    )

    # 3. 动态加载 T-shape 模型到 Gazebo 中
    # 默认 Building Editor 会生成 model.sdf 文件
    t_shape_sdf_path = os.path.join(models_dir, 'T-shape-model', 'model.sdf')
    spawn_wall = Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=[
            '-entity', 't_shape_wall',
            '-file', t_shape_sdf_path,
            # 你可以修改下面的坐标，确保墙壁不会正好压在小车身上 (小车默认可能在 0,0)
            '-x', '0.0', 
            '-y', '0.0',
            '-z', '0.0'
        ],
        output='screen'
    )

    # 4. 启动避障控制节点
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