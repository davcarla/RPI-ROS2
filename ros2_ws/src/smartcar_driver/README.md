# smartcar_driver

ROS2 (Jazzy) driver package for the Freenove 4WD Smart Car. See the top-level
[HARDWARE.md](../../../HARDWARE.md) for the hardware map.

## Nodes

### `motor_driver`
Subscribes to `cmd_vel` (`geometry_msgs/Twist`) and drives the 4 wheels via the
PCA9685 using skid-steer mixing. Includes a watchdog that stops the motors if no
command arrives within `cmd_timeout`.

| Parameter | Default | Meaning |
|-----------|---------|---------|
| `i2c_address` | `64` (0x40) | PCA9685 I2C address |
| `i2c_bus` | `1` | I2C bus number |
| `pwm_freq` | `50` | PWM frequency (Hz) |
| `simulate` | `false` | No I2C writes — for dev off the Pi |
| `wheel_separation` | `0.12` | Track width (m) |
| `max_linear_speed` | `1.0` | m/s mapped to full duty |
| `max_motor_duty` | `4095` | Max PWM duty |
| `min_duty` | `0` | Deadband floor |
| `cmd_timeout` | `0.5` | Watchdog timeout (s) |
| `cmd_vel_topic` | `cmd_vel` | Input topic |

## Build & run (on the RPi)

```bash
cd ~/RPI-ROS2/ros2_ws
rosdep install --from-paths src --ignore-src -r -y    # first time
colcon build --packages-select smartcar_driver
source install/setup.bash
ros2 launch smartcar_driver motor_driver.launch.py
```

Dependency: `pip install smbus2` (used by the PCA9685 driver).

### Drive it
```bash
# keyboard teleop
ros2 run teleop_twist_keyboard teleop_twist_keyboard
# or a one-off forward nudge
ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist '{linear: {x: 0.3}}'
```

### Dev on a laptop (no hardware)
```bash
ros2 run smartcar_driver motor_driver --ros-args -p simulate:=true
```
