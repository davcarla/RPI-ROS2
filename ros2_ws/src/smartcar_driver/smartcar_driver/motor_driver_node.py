"""motor_driver node: geometry_msgs/Twist (cmd_vel) -> SmartCar 4WD motors.

Skid-steer mixing (no encoders -> open-loop):
    v_left  = linear.x - angular.z * wheel_separation / 2
    v_right = linear.x + angular.z * wheel_separation / 2
Each side velocity is normalised by max_linear_speed and scaled to motor duty.

A watchdog stops the motors if no cmd_vel arrives within `cmd_timeout` seconds.
"""

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist

from .motor import Motor, DUTY_MAX


class MotorDriver(Node):
    def __init__(self):
        super().__init__('motor_driver')

        # --- parameters ---
        self.declare_parameter('i2c_address', 0x40)
        self.declare_parameter('i2c_bus', 1)
        self.declare_parameter('pwm_freq', 50)
        self.declare_parameter('simulate', False)
        self.declare_parameter('wheel_separation', 0.12)   # m, track width
        self.declare_parameter('max_linear_speed', 1.0)    # m/s mapped to full duty
        self.declare_parameter('max_motor_duty', DUTY_MAX)
        self.declare_parameter('min_duty', 0)              # deadband floor (skip tiny duties)
        self.declare_parameter('cmd_timeout', 0.5)         # s watchdog
        self.declare_parameter('cmd_vel_topic', 'cmd_vel')

        p = self.get_parameter
        self.wheel_separation = p('wheel_separation').value
        self.max_linear_speed = p('max_linear_speed').value
        self.max_motor_duty = int(p('max_motor_duty').value)
        self.min_duty = int(p('min_duty').value)
        self.cmd_timeout = p('cmd_timeout').value
        simulate = p('simulate').value

        self.motor = Motor(
            address=int(p('i2c_address').value),
            busnum=int(p('i2c_bus').value),
            pwm_freq=int(p('pwm_freq').value),
            simulate=simulate,
            logger=self.get_logger(),
        )

        topic = p('cmd_vel_topic').value
        self.sub = self.create_subscription(Twist, topic, self._on_cmd_vel, 10)
        self._last_cmd_time = self.get_clock().now()
        self._stopped = True

        # watchdog at 10 Hz
        self.create_timer(0.1, self._watchdog)

        self.get_logger().info(
            f"motor_driver started (simulate={simulate}, topic='{topic}', "
            f"wheel_separation={self.wheel_separation} m, "
            f"max_linear_speed={self.max_linear_speed} m/s)"
        )

    def _vel_to_duty(self, v):
        if self.max_linear_speed <= 0.0:
            return 0
        norm = max(-1.0, min(1.0, v / self.max_linear_speed))
        duty = int(norm * self.max_motor_duty)
        if 0 < abs(duty) < self.min_duty:
            duty = 0
        return duty

    def _on_cmd_vel(self, msg: Twist):
        v = msg.linear.x
        w = msg.angular.z
        half = self.wheel_separation / 2.0
        v_left = v - w * half
        v_right = v + w * half

        duty_left = self._vel_to_duty(v_left)
        duty_right = self._vel_to_duty(v_right)

        self.motor.set_side(duty_left, duty_right)
        self._last_cmd_time = self.get_clock().now()
        self._stopped = False

    def _watchdog(self):
        if self._stopped:
            return
        elapsed = (self.get_clock().now() - self._last_cmd_time).nanoseconds / 1e9
        if elapsed > self.cmd_timeout:
            self.motor.stop()
            self._stopped = True
            self.get_logger().warn(
                f"cmd_vel timeout ({elapsed:.2f}s > {self.cmd_timeout}s) -> motors stopped"
            )

    def destroy_node(self):
        try:
            self.motor.close()
        finally:
            super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = MotorDriver()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
