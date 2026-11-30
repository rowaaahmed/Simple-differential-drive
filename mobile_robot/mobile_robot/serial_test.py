
import rclpy
from rclpy.node import Node

import serial


class SerialTest(Node):

    def __init__(self):
        super().__init__('serial_test')

        # Serial configuration
        self.serial_port = '/dev/ttyACM0'
        self.baudrate = 115200

        try:
            self.ser = serial.Serial(
                self.serial_port,
                self.baudrate,
                timeout=0.1
            )

            self.get_logger().info(
                'Serial connection established!'
            )

        except serial.SerialException as e:

            self.get_logger().error(
                f'Failed to open serial port: {e}'
            )

            raise

        # Send a message every second
        self.timer = self.create_timer(
            1.0,
            self.serial_callback
        )

    def serial_callback(self):

        # Send message to Arduino
        message = 'HELLO ROS2\n'

        self.ser.write(message.encode('utf-8'))

        self.get_logger().info(
            f'Sent: {message.strip()}'
        )

        # Read Arduino response
        response = self.ser.readline().decode(
            'utf-8',
            errors='replace'
        ).strip()

        if response:
            self.get_logger().info(
                f'Arduino response: {response}'
            )

    def destroy_node(self):

        if hasattr(self, 'ser') and self.ser.is_open:
            self.ser.close()

        super().destroy_node()


def main(args=None):

    rclpy.init(args=args)

    node = SerialTest()

    try:
        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()