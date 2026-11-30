# Simple-differential-drive

A ROS 2 package (`mobile_robot`) that drives a two-wheel differential drive robot through an Arduino over serial. Velocity commands from the keyboard (`/cmd_vel`) are converted to left/right wheel PWM values and sent to the Arduino, while the robot model is shown in RViz2.

## How it works

```
teleop_twist_keyboard ──/cmd_vel──▶ differential_drive_controller ──serial (USB)──▶ Arduino ──▶ motors
                                              │
                                              └──/joint_states──▶ robot_state_publisher ──▶ RViz2
```

1. `teleop_twist_keyboard` publishes `geometry_msgs/Twist` on `/cmd_vel`.
2. The `controller` node applies differential drive inverse kinematics:
   - `ω_left  = (v - ω · L/2) / r`
   - `ω_right = (v + ω · L/2) / r`
3. Wheel speeds are scaled to PWM in the range `-255` to `255` and sent to the Arduino as `left_pwm,right_pwm\n`.
4. The node publishes `/joint_states` so the wheels turn in RViz2.
5. If no command arrives for 0.5 s, the robot stops (sends `0,0`).

## Repository structure

```
mobile_robot/
├── launch/display.launch.xml     # robot_state_publisher + RViz2 + controller
├── mobile_robot/controller.py    # differential drive controller node (serial to Arduino)
├── mobile_robot/serial_test.py   # simple serial connection test node
├── urdf/mobile_robot.urdf        # robot model (base_link + two wheels)
├── package.xml
└── setup.py
```

## Requirements

- Ubuntu with ROS 2 (Humble or newer)
- Arduino connected over USB on **`/dev/ttyACM0`**, running a sketch that reads `left_pwm,right_pwm\n` at **115200 baud**
- ROS 2 packages:

```bash
sudo apt install ros-$ROS_DISTRO-robot-state-publisher \
                 ros-$ROS_DISTRO-rviz2 \
                 ros-$ROS_DISTRO-teleop-twist-keyboard \
                 python3-serial
```

## Installation

```bash
mkdir -p ~/ros2_ws/src
cd ~/ros2_ws/src
git clone https://github.com/rowaaahmed/Simple-differential-drive.git
cd ~/ros2_ws
colcon build --packages-select mobile_robot
source install/setup.bash
```

## Connect the Arduino

The controller opens **`/dev/ttyACM0`** at **115200 baud** on startup. If the port is not available, the node will fail to start.

1. Plug in the Arduino and confirm the port:

   ```bash
   ls /dev/ttyACM*
   ```

   The output must show `/dev/ttyACM0`.

2. Give your user permission to access the serial port (one time only, then log out and back in):

   ```bash
   sudo usermod -aG dialout $USER
   ```

3. Close the Arduino IDE Serial Monitor. Only one program can use the port at a time.

Optional: test the serial link before running the robot.

```bash
ros2 run mobile_robot serial_test
```

This sends `HELLO ROS2` every second and prints any reply from the Arduino.

## Usage

### Terminal 1: launch the robot

```bash
cd ~/ros2_ws
source install/setup.bash
ros2 launch mobile_robot display.launch.xml
```

This starts:
- `robot_state_publisher` (loads the URDF)
- `rviz2`
- `differential_drive_controller` (connects to the Arduino)

You should see `Connected to Arduino on /dev/ttyACM0` in the terminal.

In RViz2, set **Fixed Frame** to `base_link`, then add a **RobotModel** display (Description Topic: `/robot_description`).

### Terminal 2: keyboard teleoperation

```bash
source /opt/ros/$ROS_DISTRO/setup.bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

Keep this terminal focused and use the keys to drive:

| Key | Action |
|-----|--------|
| `i` | Forward |
| `,` | Backward |
| `j` | Rotate left |
| `l` | Rotate right |
| `k` | Stop |
| `q` / `z` | Increase / decrease max speed |

The robot stops automatically 0.5 s after the last key press.

## Controller parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `wheel_radius` | `0.033` m | Wheel radius |
| `wheel_separation` | `0.16` m | Distance between wheels |
| `max_wheel_speed` | `25.0` rad/s | Wheel speed mapped to PWM 255 |
| `serial_port` | `/dev/ttyACM0` | Arduino serial port |
| `baudrate` | `115200` | Serial baud rate |

## Topics

| Topic | Type | Direction |
|-------|------|-----------|
| `/cmd_vel` | `geometry_msgs/Twist` | Subscribed |
| `/joint_states` | `sensor_msgs/JointState` | Published |

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `could not open port /dev/ttyACM0` | Check the cable, run `ls /dev/ttyACM*`, close the Serial Monitor |
| `Permission denied` on the port | Add your user to `dialout` and log in again |
| Robot does not move | Make sure the teleop terminal is focused; check the Arduino sketch uses 115200 baud and the `left,right` format |
| Robot model not visible in RViz2 | Set Fixed Frame to `base_link` and add a RobotModel display |
| Arduino appears as `/dev/ttyACM1` | Unplug other USB serial devices or change `serial_port` in `controller.py` |
