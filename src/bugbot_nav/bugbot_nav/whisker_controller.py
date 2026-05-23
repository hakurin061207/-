#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from gazebo_msgs.msg import ContactsState
import random

class WhiskerController(Node):
    def __init__(self):
        super().__init__('whisker_controller')

        # ---------------- 1. 声明发布者和订阅者 ----------------
        self.cmd_vel_pub = self.create_publisher(Twist, '/cmd_vel', 10)

        self.left_bumper_sub = self.create_subscription(
            ContactsState, '/left_bumper', self.left_bumper_callback, 10)
        self.right_bumper_sub = self.create_subscription(
            ContactsState, '/right_bumper', self.right_bumper_callback, 10)

        # ---------------- 2. 状态机与传感器变量初始化 ----------------
        self.left_contact = False
        self.right_contact = False
        
        # 状态机定义: 'FORWARD' (巡航), 'BACKWARD' (倒车), 'TURN' (转向)
        self.current_state = 'FORWARD'
        self.state_start_time = self.get_clock().now()

        # 运动控制参数 (你可以根据小车的实际尺寸调整)
        self.forward_speed = 0.3    # 直行线速度 (m/s)
        self.backward_speed = -0.2  # 倒车线速度 (m/s)
        self.turn_speed = 1.0       # 转向角速度 (rad/s)
        
        # 避障动作持续时间
        self.backup_duration = 1.0  # 倒车持续时间 (秒)
        self.turn_duration = 1.5    # 常规转向持续时间 (秒)
        self.large_turn_duration = 2.5 # 双侧碰撞时的大角度转向时间 (秒)

        self.current_turn_dir = 1.0 # 1.0 为左转, -1.0 为右转
        self.current_turn_time = self.turn_duration # 当前需要转向的时间

        # ---------------- 3. 创建控制循环定时器 (10Hz) ----------------
        self.timer = self.create_timer(0.1, self.control_loop)
        self.get_logger().info("Whisker Controller Node has been started. Cruising...")

    def left_bumper_callback(self, msg):
        """左侧触须回调函数"""
        # 如果 states 列表不为空，说明发生物理碰撞
        self.left_contact = len(msg.states) > 0

    def right_bumper_callback(self, msg):
        """右侧触须回调函数"""
        # 如果 states 列表不为空，说明发生物理碰撞
        self.right_contact = len(msg.states) > 0

    def control_loop(self):
        """核心状态机控制循环"""
        msg = Twist()
        now = self.get_clock().now()
        elapsed_time = (now - self.state_start_time).nanoseconds / 1e9 # 转换为秒

        # ================= 状态 1: 默认巡航 =================
        if self.current_state == 'FORWARD':
            # 检测是否发生碰撞
            if self.left_contact or self.right_contact:
                self.current_state = 'BACKWARD'
                self.state_start_time = now
                self.get_logger().warn("Collision detected! Backing up...")

                # 决定接下来的转向方向和时间
                if self.left_contact and self.right_contact:
                    # 同时碰撞：随机选择方向，且大角度旋转
                    self.current_turn_dir = random.choice([1.0, -1.0])
                    self.current_turn_time = self.large_turn_duration
                    self.get_logger().info("Both whiskers hit! Random large turn scheduled.")
                elif self.left_contact:
                    # 仅左侧碰撞：向右转
                    self.current_turn_dir = -1.0
                    self.current_turn_time = self.turn_duration
                    self.get_logger().info("Left whisker hit! Will turn RIGHT.")
                elif self.right_contact:
                    # 仅右侧碰撞：向左转
                    self.current_turn_dir = 1.0
                    self.current_turn_time = self.turn_duration
                    self.get_logger().info("Right whisker hit! Will turn LEFT.")
            else:
                # 正常直行
                msg.linear.x = self.forward_speed
                msg.angular.z = 0.0

        # ================= 状态 2: 倒车避险 =================
        elif self.current_state == 'BACKWARD':
            if elapsed_time >= self.backup_duration:
                # 倒车完成，切换到转向状态
                self.current_state = 'TURN'
                self.state_start_time = now
                self.get_logger().info("Finished backing up. Now turning...")
            else:
                msg.linear.x = self.backward_speed
                msg.angular.z = 0.0

        # ================= 状态 3: 原地转向 =================
        elif self.current_state == 'TURN':
            if elapsed_time >= self.current_turn_time:
                # 转向完成，恢复巡航状态
                self.current_state = 'FORWARD'
                self.state_start_time = now
                self.get_logger().info("Finished turning. Resuming FORWARD cruise.")
            else:
                msg.linear.x = 0.0
                msg.angular.z = self.turn_speed * self.current_turn_dir

        # 发布控制指令
        self.cmd_vel_pub.publish(msg)

def main(args=None):
    rclpy.init(args=args)
    node = WhiskerController()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info("Shutting down controller...")
    finally:
        # 退出前发送停止指令，确保小车停下
        stop_msg = Twist()
        node.cmd_vel_pub.publish(stop_msg)
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()