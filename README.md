# RPI-ROS2

ROS2 files for a Raspberry Pi 4 running Ubuntu 24.04 (Noble) with **ROS2 Jazzy Jalisco**.

This repository is authored/version-controlled on macOS and deployed to the RPI4
for building and running.

## Layout

- `ros2_ws/src/` — ROS2 packages (created as needed)

## Workflow

1. Edit packages here on macOS.
2. Push to GitHub: `git push`.
3. On the RPI4: `git pull`, then build with `colcon build` from the workspace root.
