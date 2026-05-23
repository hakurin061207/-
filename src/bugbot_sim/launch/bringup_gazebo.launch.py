import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, ExecuteProcess
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
import xacro

def generate_launch_description():
    # 1. 设置包名和文件路径 (请把 bugbot_sim 替换为你真实的包名)
    pkg_name = 'bugbot_sim'
    pkg_share = get_package_share_directory(pkg_name)
    xacro_file = os.path.join(pkg_share, 'urdf', 'robot.urdf.xacro')

    # 2. 使用 xacro 模块将 xacro 文件解析为完整的 URDF 字符串
    doc = xacro.process_file(xacro_file)
    robot_description = {'robot_description': doc.toxml()}

    # 3. 节点：robot_state_publisher (负责发布 /robot_description 和 TF)
    node_robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[robot_description] # 传入解析后的 URDF 模型
    )

    # 4. 动作：包含 gazebo_ros 的标准启动文件来启动空Gazebo世界
    gazebo_pkg_share = get_package_share_directory('gazebo_ros')
    gazebo_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(gazebo_pkg_share, 'launch', 'gazebo.launch.py')
        )
    )

    # 5. 节点：spawn_entity.py (请求 Gazebo 在环境中生成我们的小车)
    node_spawn_entity = Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=[
            '-topic', 'robot_description', # 从刚才发布的topic获取模型
            '-entity', 'my_ant_robot'      # 小车在Gazebo里的名字
        ],
        output='screen'
    )

    # 6. 返回启动描述
    return LaunchDescription([
        node_robot_state_publisher,
        gazebo_launch,
        node_spawn_entity
    ])