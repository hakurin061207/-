# 🐞 Bugbot Sim & Nav - 差速触须避障小车仿真

基于 **ROS 2 (Humble)** 和 **Gazebo** 的差速驱动小车仿真项目。小车配备了左右两侧的触须（碰撞传感器），通过一个基于状态机的“碰撞-后退-转向 (Bump-and-Go)”控制器，在自定义的 T 形和 U 形迷宫/墙壁环境中实现自动化探索与避障。

## 🛠️ 环境依赖 (Prerequisites)

- **操作系统**: Ubuntu 22.04 LTS
- **ROS 2 版本**: Humble Hawksbill
- **仿真器**: Gazebo Classic 11
- **核心依赖包**:
  ```bash
  sudo apt install ros-humble-gazebo-ros-pkgs ros-humble-xacro ros-humble-geometry-msgs
  ```

## 📂 目录结构 (Workspace Structure)

工作空间为 `~/my_car_ws`，核心结构如下：

```text
my_car_ws/
├── building_editor_models/         # Gazebo 墙壁模型存放目录
│   ├── T-shape-model/              # T形 墙壁模型
│   └── U-shape-model/              # U形 墙壁模型
└── src/
    ├── bugbot_sim/                 # [ament_cmake] 仿真环境与底层包
    │   ├── launch/
    │   │   ├── bringup_gazebo.launch.py   # 启动基础小车与空白世界
    │   │   ├── t_shape_sim.launch.py      # 一键启动 T形 场景 + 控制器
    │   │   └── u_shape_sim.launch.py      # 一键启动 U形 场景 + 控制器
    │   ├── urdf/
    │   │   └── robot.urdf.xacro           # 小车 Xacro 物理与传感器模型
    │   └── CMakeLists.txt
    └── bugbot_nav/                 # [ament_python] 算法控制包
        ├── bugbot_nav/
        │   └── whisker_controller.py      # 核心触须避障状态机节点
        ├── setup.py
        └── package.xml
```

## 🚀 编译与运行 (Build & Run)

### 1. 编译工作空间
打开终端，进入工作空间并编译所有包：
```bash
cd ~/my_car_ws
colcon build
source install/setup.bash
```
我已经将上述提到的功能实现了，现在我想给这辆小车多加一些功能，我需要你评估可行性。上面加装一个雷达，利用雷达构建全局代价地图，对于未经过的地区
### 2. 运行仿真场景

本项目提供了集成了物理环境、模型加载与控制算法的一键启动脚本：

- **运行 T 形场景**：
  ```bash
  ros2 launch bugbot_sim t_shape_sim.launch.py
  ```

- **运行 U 形场景**：
  ```bash
  ros2 launch bugbot_sim u_shape_sim.launch.py
  ```

*(注：启动后 Gazebo 窗口会自动弹出，小车将立刻开始巡航避障，控制器状态会打印在终端中。)*

## 🧠 核心算法: 触须避障状态机 (Whisker Controller)

控制节点 `whisker_controller.py` 使用一个非阻塞的 10Hz 循环状态机来实现避障逻辑，包含三个主要状态：

1. **`FORWARD` (巡航)**:
   - 小车以固定速度直行 (`v=0.3 m/s, w=0.0 rad/s`)。
   - 监听传感器，如果发生碰撞，计算转向策略并切换到 `BACKWARD`。
2. **`BACKWARD` (倒车避险)**:
   - 盲区保护机制，固定时长（如1.0秒）向后倒车。
3. **`TURN` (转向脱困)**:
   - **仅左侧碰撞**：向右转，时长 1.5s。
   - **仅右侧碰撞**：向左转，时长 1.5s。
   - **两侧同时碰撞**：随机向左或向右进行大角度旋转，时长 2.5s。
   - 转向结束后，恢复至 `FORWARD` 状态。

## 📡 节点接口列表 (ROS 2 Topics)

- **订阅 (Subscriptions)**:
  - `/left_bumper` (`gazebo_msgs/msg/ContactsState`): 左侧触须物理碰撞反馈。
  - `/right_bumper` (`gazebo_msgs/msg/ContactsState`): 右侧触须物理碰撞反馈。
- **发布 (Publications)**:
  - `/cmd_vel` (`geometry_msgs/msg/Twist`): 下发给 Gazebo 差速插件的底层运动控制指令。

## ⚠️ 常见问题排查 (Troubleshooting)

1. **模型生成位置导致小车弹飞**
   如果启动场景时小车被“弹飞”，通常是因为 `spawn_entity.py` 将墙壁正好生成在小车出生点（重叠）引起的。请修改 `launch` 文件中的 `-x, -y` 参数，或在 Gazebo Building Editor 中调整原点留出空地。

2. **碰到墙壁后控制器没有反应**
   确保小车 URDF 中 bumper 插件发布的数据带有正确的 ROS 2 话题名。可以通过以下命令验证传感器是否有数据输出：
   ```bash
   ros2 topic echo /left_bumper
   ```
   *注意：如果能 `echo` 到数据但节点不响应，可能是 QoS（服务质量）策略不匹配。可以在 `whisker_controller.py` 的订阅者中引入 `SensorDataQoS` (Best Effort)。*

---
**Author**: []  
**Date**: [2026.5.27]