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
        # 话题更名：改为更高优先级的 /cmd_vel_tactile
        self.cmd_vel_pub = self.create_publisher(Twist, '/cmd_vel_tactile', 10)

        self.left_bumper_sub = self.create_subscription(
            ContactsState, '/left_bumper', self.left_bumper_callback, 10)
        self.right_bumper_sub = self.create_subscription(
            ContactsState, '/right_bumper', self.right_bumper_callback, 10)

        # ---------------- 2. 状态机与传感器变量初始化 ----------------
        self.left_contact = False
        self.right_contact = False
        
        # 状态机定义: 'IDLE' (静默/交出控制权), 'BACKWARD' (倒车抢断), 'TURN' (转向抢断)
        self.current_state = 'IDLE'
        self.state_start_time = self.get_clock().now()

        # 运动控制参数
        self.backward_speed = -0.2  # 倒车线速度 (m/s)
        self.turn_speed = 1.0       # 转向角速度 (rad/s)
        
        # 避障动作持续时间
        self.backup_duration = 1.0     # 倒车持续时间 (秒)
        self.turn_duration = 1.5       # 常规转向持续时间 (秒)
        self.large_turn_duration = 2.5 # 双侧碰撞时的大角度转向时间 (秒)

        self.current_turn_dir = 1.0    # 1.0 为左转, -1.0 为右转
        self.current_turn_time = self.turn_duration

        # ---------------- 3. 创建控制循环定时器 (10Hz) ----------------
        self.timer = self.create_timer(0.1, self.control_loop)
        self.get_logger().info("Tactile Override Node started. System in IDLE state (Nav2 in control).")

    def left_bumper_callback(self, msg):
        """左侧触须回调函数"""
        self.left_contact = len(msg.states) > 0

    def right_bumper_callback(self, msg):
        """右侧触须回调函数"""
        self.right_contact = len(msg.states) > 0

    def control_loop(self):
        """核心状态机控制循环"""
        now = self.get_clock().now()
        elapsed_time = (now - self.state_start_time).nanoseconds / 1e9 # 转换为秒

        # ================= 状态 1: 静默状态 (Nav2 掌权) =================
        if self.current_state == 'IDLE':
            if self.left_contact or self.right_contact:
                # 触发碰撞！切换状态并准备抢断控制权
                self.current_state = 'BACKWARD'
                self.state_start_time = now
                self.get_logger().warn("🚨 COLLISION DETECTED! Overriding Nav2. Executing BACKWARD escape.")

                if self.left_contact and self.right_contact:
                    self.current_turn_dir = random.choice([1.0, -1.0])
                    self.current_turn_time = self.large_turn_duration
                    self.get_logger().info("   -> Both whiskers hit. Scheduled large random turn.")
                elif self.left_contact:
                    self.current_turn_dir = -1.0
                    self.current_turn_time = self.turn_duration
                    self.get_logger().info("   -> Left whisker hit. Scheduled RIGHT turn.")
                elif self.right_contact:
                    self.current_turn_dir = 1.0
                    self.current_turn_time = self.turn_duration
                    self.get_logger().info("   -> Right whisker hit. Scheduled LEFT turn.")
            else:
                # 【关键修改】不发生碰撞时，不调用 publish()。
                # 保持静默，让 twist_mux 自动超时 fallback 到低优先级的 Nav2
                pass

        # ================= 状态 2: 倒车避险 (抢断中) =================
        elif self.current_state == 'BACKWARD':
            if elapsed_time >= self.backup_duration:
                self.current_state = 'TURN'
                self.state_start_time = now
                self.get_logger().info("🔄 Backup complete. Executing TURN maneuver.")
            else:
                msg = Twist()
                msg.linear.x = self.backward_speed
                msg.angular.z = 0.0
                self.cmd_vel_pub.publish(msg)

        # ================= 状态 3: 原地转向 (抢断中) =================
        elif self.current_state == 'TURN':
            if elapsed_time >= self.current_turn_time:
                self.current_state = 'IDLE'
                self.state_start_time = now
                self.get_logger().info("✅ Escape maneuver complete. Handing control back to Nav2. Entering IDLE.")
            else:
                msg = Twist()
                msg.linear.x = 0.0
                msg.angular.z = self.turn_speed * self.current_turn_dir
                self.cmd_vel_pub.publish(msg)

def main(args=None):
    rclpy.init(args=args)
    node = WhiskerController()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info("Shutting down tactile override controller...")
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()