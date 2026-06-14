import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, AppendEnvironmentVariable, GroupAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node, SetRemap

def generate_launch_description():
    bugbot_sim_dir = get_package_share_directory('bugbot_sim')

    # 1. 启动基础环境 (包含小车模型、基础Gazebo、TF发布)
    bringup_gazebo_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(bugbot_sim_dir, 'launch', 'bringup_gazebo.launch.py')
        )
    )

    # 2. 设置 GAZEBO_MODEL_PATH 环境变量
    models_dir = os.path.expanduser('~/my_car_ws/building_editor_models')
    set_model_path = AppendEnvironmentVariable(
        'GAZEBO_MODEL_PATH', models_dir
    )

    # 3. 动态加载 T-shape 墙壁模型
    t_shape_sdf_path = os.path.join(models_dir, 'T-shape-model', 'model.sdf')
    spawn_wall = Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=[
            '-entity', 't_shape_wall',
            '-file', t_shape_sdf_path,
            '-x', '0.0', 
            '-y', '0.0',
            '-z', '0.0'
        ],
        output='screen'
    )

    # ================= 包容体系结构 (多路复用与节点) =================

    # 4. 启动多路复用器 (Twist Mux)
    twist_mux_config = os.path.join(bugbot_sim_dir, 'config', 'twist_mux.yaml')
    node_twist_mux = Node(
        package='twist_mux',
        executable='twist_mux',
        output='screen',
        parameters=[twist_mux_config, {'use_sim_time': True}],
        # 将复用器选出的最终速度，输出给小车底盘真正订阅的 /cmd_vel
        remappings=[('/cmd_vel_out', '/cmd_vel')] 
    )

    # 5. 启动底层本能：触须避障控制节点
    whisker_controller_node = Node(
        package='bugbot_nav',
        executable='whisker_controller',
        name='whisker_controller',
        output='screen',
        # 【关键重映射】：拦截它的输出，改发到高优先级的 /cmd_vel_tactile
        remappings=[('/cmd_vel', '/cmd_vel_tactile')]
    )

    # 6. 启动高层智能：Nav2 轻量级导航系统
    nav2_params_file = os.path.join(bugbot_sim_dir, 'config', 'nav2_params.yaml')
    nav2_bringup_dir = get_package_share_directory('nav2_bringup')
    
    # 使用 GroupAction 统一重映射 Nav2 内部发布的所有 /cmd_vel
    nav2_launch_group = GroupAction([
        # 【关键重映射】：拦截 Nav2 的输出，改发到低优先级的 /cmd_vel_nav
        SetRemap(src='/cmd_vel', dst='/cmd_vel_nav'),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(nav2_bringup_dir, 'launch', 'navigation_launch.py')
            ),
            launch_arguments={
                'use_sim_time': 'true',
                'autostart': 'true',  
                'params_file': nav2_params_file
            }.items()
        )
    ])

    return LaunchDescription([
        set_model_path,
        bringup_gazebo_launch,
        spawn_wall,
        node_twist_mux,            # 必须在产生速度的节点前启动
        whisker_controller_node,   # 优先级 200
        nav2_launch_group          # 优先级 10
    ])