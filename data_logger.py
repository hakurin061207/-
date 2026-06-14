#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from nav_msgs.msg import Odometry
from geometry_msgs.msg import Twist
from gazebo_msgs.msg import ContactsState

class ReportDataLogger(Node):
    def __init__(self):
        super().__init__('report_data_logger')
        
        # 打开两个CSV文件用于记录
        self.speed_file = open('speed_record.csv', 'w')
        self.latency_file = open('latency_record.csv', 'w')
        
        # 写入表头
        self.speed_file.write("Time(s),Speed_X(m/s)\n")
        self.latency_file.write("Collision_Time,Cmd_Time,Latency(ms)\n")
        
        # 订阅话题
        self.create_subscription(Odometry, '/odom', self.odom_cb, 10)
        self.create_subscription(ContactsState, '/left_bumper', self.bumper_cb, 10)
        self.create_subscription(ContactsState, '/right_bumper', self.bumper_cb, 10)
        self.create_subscription(Twist, '/cmd_vel_tactile', self.cmd_cb, 10)
        
        self.hit_time = 0.0
        self.waiting_for_cmd = False
        
        self.get_logger().info("✅ 自动数据记录已启动！文件将保存在当前目录下。")

    def odom_cb(self, msg):
        # 以 2Hz 降采样记录速度，防止文件太大
        t = self.get_clock().now().nanoseconds / 1e9
        if int(t * 10) % 5 == 0:  
            vx = msg.twist.twist.linear.x
            self.speed_file.write(f"{t:.2f},{vx:.4f}\n")
            self.speed_file.flush()

    def bumper_cb(self, msg):
        # 侦测到碰撞且当前不在等待计算中
        if len(msg.states) > 0 and not self.waiting_for_cmd:
            self.hit_time = self.get_clock().now().nanoseconds / 1e9
            self.waiting_for_cmd = True

    def cmd_cb(self, msg):
        # 侦测到后退避障指令 (-0.2)，计算延迟
        if self.waiting_for_cmd and msg.linear.x < -0.1:
            cmd_time = self.get_clock().now().nanoseconds / 1e9
            latency_ms = (cmd_time - self.hit_time) * 1000.0
            
            # 过滤异常值，只记录合理的延迟
            if 0 < latency_ms < 1000:
                self.latency_file.write(f"{self.hit_time:.2f},{cmd_time:.2f},{latency_ms:.2f}\n")
                self.latency_file.flush()
                self.get_logger().info(f"💥 发生碰撞! 反应延迟: {latency_ms:.2f} ms")
            
            self.waiting_for_cmd = False

def main(args=None):
    rclpy.init(args=args)
    node = ReportDataLogger()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info("记录结束。")
    finally:
        node.speed_file.close()
        node.latency_file.close()
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
