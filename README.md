---

# 🐜 BugBot: 基于 ROS 2 的差速触须避障与导航仿真小车

![ROS 2](https://img.shields.io/badge/ROS_2-Humble-34a853?style=flat&logo=ros)
![Gazebo](https://img.shields.io/badge/Gazebo-Classic-ff69b4?style=flat&logo=gazebo)
![Nav2](https://img.shields.io/badge/Nav2-Navigation-blue)

本项目是一个基于 **ROS 2 (Humble)** 和 **Gazebo** 的移动机器人仿真项目。系统采用了经典的**包容体系结构 (Subsumption Architecture)**，将极简低算力的全局导航 (Nav2) 与底层硬件触觉反射 (Bumper) 相结合，使机器人能够像昆虫一样在复杂迷宫（如 U型死胡同、T型窄通道）中依靠“触觉本能”脱困。

## ✨ 核心特性 / Features

*   **包容体系结构控制流**：抛弃了过度依赖高算力雷达/视觉的建图规划，采用分层抢断机制。
    *   🧠 **高层智能 (Layer 1)**：极简轻量版 Nav2 (仅开启 RPP 纯追踪与动态滚动代价地图)，负责提供全局平滑路径，优先级 `10`。
    *   ⚡ **底层本能 (Layer 0)**：双侧物理触须状态机，平时静默，发生碰撞瞬间强行接管底盘，执行“倒退-随机大角度转向”脱困，优先级 `200`。
*   **多路复用仲裁 (Twist Mux)**：硬件级指令安全仲裁，触觉反馈反应延迟 `< 200 ms`。
*   **无地图盲走模式 (Blind Navigation)**：去除了 AMCL 和静态地图服务器，直接在 `odom` 坐标系下运行，极其节省算力。

## 📂 项目结构 / Workspace Tree

```text
my_car_ws/src/
├── bugbot_nav                 # (ament_python) 行为与控制算法包
│   └── bugbot_nav
│       └── whisker_controller.py  # 触须避障状态机节点 (底层本能)
└── bugbot_sim                 # (ament_cmake) 机器人建模与仿真环境包
    ├── config
    │   ├── nav2_params.yaml       # Nav2 轻量化配置文件 (带滚动大地图)
    │   └── twist_mux.yaml         # 速度指令优先级仲裁配置
    ├── launch
    │   ├── bringup_gazebo.launch.py # 基础仿真环境与底层节点启动
    │   ├── t_shape_sim.launch.py    # T型迷宫综合启动脚本
    │   └── u_shape_sim.launch.py    # U型死胡同综合启动脚本 (测试局部极小值脱困)
    ├── urdf
    │   └── robot.urdf.xacro       # 差速小车 URDF 模型 (含触须碰撞插件及雷达)
    └── worlds                     # 仿真世界文件目录
```

## 🛠️ 环境依赖 / Prerequisites

*   Ubuntu 22.04 + **ROS 2 Humble**
*   Gazebo Classic
*   关键 ROS 2 依赖包安装：
    ```bash
    sudo apt install ros-humble-navigation2 ros-humble-nav2-bringup
    sudo apt install ros-humble-gazebo-ros-pkgs ros-humble-twist-mux
    sudo apt install ros-humble-joint-state-publisher
    ```

## 🚀 编译与运行 / Build & Run

### 1. 编译工作空间
```bash
cd ~/my_car_ws
colcon build --symlink-install
source install/setup.bash
```

### 2. 启动仿真环境
项目提供了两个典型的极限测试场景：

**测试 T型窄通道迷宫：**
```bash
ros2 launch bugbot_sim t_shape_sim.launch.py
```
**测试 U型死胡同 (局部极小值陷阱测试)：**
```bash
ros2 launch bugbot_sim u_shape_sim.launch.py
```

### 3. 操作说明 (极简版)
1. 启动 launch 文件后，Gazebo 和 RViz2 将自动打开。
2. ⚠️ **注意**：由于采用盲走模式，**无需**使用 `2D Pose Estimate` 初始化位姿。
3. 确保 RViz2 的 `Global Options -> Fixed Frame` 设置为 `odom`。
4. 直接点击顶部工具栏的 **`Nav2 Goal`**，在地图空白处任意点击给定目标点。
5. 观察小车行为：当 Nav2 的规划试图穿墙或陷入死角时，**触须（Bumper）碰到墙壁会瞬间触发抢断**，小车后退并转向，重新寻找出路！

## 📊 性能指标 / Performance Metrics

得益于包容体系结构的设计，本项目在仿真环境中达到了以下指标验证：

| 指标 | 测试结果 | 说明 |
| :--- | :--- | :--- |
| **行走速度** | `0.06 - 0.08 m/s` | Nav2 平滑限速与底层实际速度输出一致。 |
| **反应延迟** | `150 - 180 ms` | 从触须触发（Gazebo Plugin）到倒车指令发出（`/cmd_vel_tactile`）的系统延迟。 |
| **局部极小值脱困**| `成功` | 在传统 DWA/RPP 极易卡死的 U 型地图中，依靠触须硬切控制权实现 `100%` 破局。 |
| **迷宫综合成功率**| `> 80%` | T型通道与U型通道的综合到达成功率。 |

*(注：详细的反应延迟与速度曲线，可通过项目配套的 `data_logger.py` 脚本导出为 CSV 并绘制成图表。)*

---
**Author:** Hakurin
**License:** Apache License 2.0