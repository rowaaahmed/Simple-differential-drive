#!/usr/bin/env python3

import time

import rclpy
from rclpy.node import Node

import serial

from geometry_msgs.msg import Twist
from sensor_msgs.msg import JointState


class DifferentialDriveController(Node):

    def __init__(self):
        super().__init__('differential_drive_controller')

        # Parameters
        self.declare_parameter('wheel_radius', 0.033)
        self.declare_parameter('wheel_separation', 0.16)
        self.declare_parameter('max_wheel_speed', 25.0)
        self.declare_parameter('serial_port', '/dev/ttyACM0')
        self.declare_parameter('baudrate', 115200)

        self.wheel_radius = self.get_parameter('wheel_radius').value
        self.wheel_separation = self.get_parameter('wheel_separation').value
        self.max_wheel_speed = self.get_parameter('max_wheel_speed').value

        port = self.get_parameter('serial_port').value
        baudrate = self.get_parameter('baudrate').value

        # Serial connection
        self.ser = serial.Serial(
            port,
            baudrate,
            timeout=0.01,
            write_timeout=0.1
        )

        time.sleep(2)
        self.ser.reset_input_buffer()

        self.get_logger().info(f'Connected to Arduino on {port}')

        # Wheel states
        self.left_position = 0.0
        self.right_position = 0.0

        self.left_velocity = 0.0
        self.right_velocity = 0.0

        self.left_joint = 'left_wheel_joint'
        self.right_joint = 'right_wheel_joint'

        self.last_cmd_time = self.get_clock().now()
        self.previous_time = self.get_clock().now()

        # ROS 2 interfaces
        self.create_subscription(
            Twist,
            '/cmd_vel',
            self.cmd_vel_callback,
            10
        )

        self.joint_pub = self.create_publisher(
            JointState,
            '/joint_states',
            10
        )

        self.create_timer(0.02, self.update)

        self.get_logger().info('Differential drive controller started.')

    def cmd_vel_callback(self, msg):

        v = msg.linear.x
        w = msg.angular.z

        # Differential drive inverse kinematics
        self.left_velocity = (
            v - w * self.wheel_separation / 2
        ) / self.wheel_radius

        self.right_velocity = (
            v + w * self.wheel_separation / 2
        ) / self.wheel_radius

        self.last_cmd_time = self.get_clock().now()

    def velocity_to_pwm(self, velocity):

        pwm = velocity / self.max_wheel_speed * 255

        return int(max(-255, min(255, pwm)))

    def update(self):

        current_time = self.get_clock().now()

        dt = (current_time - self.previous_time).nanoseconds / 1e9
        self.previous_time = current_time

        # Stop if no command is received for 0.5 seconds
        elapsed = (
            current_time - self.last_cmd_time
        ).nanoseconds / 1e9

        if elapsed > 0.5:
            self.left_velocity = 0.0
            self.right_velocity = 0.0

        # Convert wheel velocities to PWM
        left_pwm = self.velocity_to_pwm(self.left_velocity)
        right_pwm = self.velocity_to_pwm(self.right_velocity)

        # Send commands to Arduino
        command = f'{left_pwm},{right_pwm}\n'

        try:
            self.ser.write(command.encode('utf-8'))
            # self.get_logger().info(f'Sent to Arduino: {command.strip()}')

            # Read Arduino response
            if self.ser.in_waiting:
                response = self.ser.readline().decode(
                    'utf-8',
                    errors='replace'
                ).strip()

                if response:
                    self.get_logger().info(f'Arduino: {response}')

        except serial.SerialException as e:
            self.get_logger().error(f'Serial communication error: {e}')
            self.left_velocity = 0.0
            self.right_velocity = 0.0

        # Update wheel positions
        self.left_position += self.left_velocity * dt
        self.right_position += self.right_velocity * dt

        # Publish joint states
        msg = JointState()
        msg.header.stamp = current_time.to_msg()

        msg.name = [
            self.left_joint,
            self.right_joint
        ]

        msg.position = [
            self.left_position,
            self.right_position
        ]

        msg.velocity = [
            self.left_velocity,
            self.right_velocity
        ]

        self.joint_pub.publish(msg)

    def destroy_node(self):

        if self.ser.is_open:
            try:
                self.ser.write(b'0,0\n')
                self.ser.close()
            except serial.SerialException:
                pass

        super().destroy_node()


def main(args=None):

    rclpy.init(args=args)

    node = DifferentialDriveController()

    try:
        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()