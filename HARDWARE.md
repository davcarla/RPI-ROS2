# Freenove Smart Car — Hardware Reference

Hardware map for the Freenove 4WD Smart Car Kit (Raspberry Pi 4, Ubuntu 24.04,
target **ROS2 Jazzy**). Every value below was extracted directly from the
original FreeNove Python code in [`SmartCar/`](SmartCar/) so it reflects the
actual wiring/firmware behaviour, not a generic datasheet.

> **Porting note (read first).** The original code targets Raspberry Pi OS and
> uses libraries that are problematic on Ubuntu 24.04:
> - `RPi.GPIO` → use **`lgpio`** or **`gpiozero`** (RPi.GPIO does not work on Pi 5 and is flaky on recent kernels).
> - `smbus` → use **`smbus2`**.
> - `picamera` (legacy) → use **`picamera2`** / **libcamera** (legacy stack is gone in Ubuntu 24.04).
> - `rpi_ws281x` → needs root/PWM; consider **`rpi5-ws2812`**/SPI or keep on a dedicated process.

---

## 1. Buses & device addresses

| Bus | Device | Address | Purpose |
|-----|--------|---------|---------|
| I2C-1 | PCA9685 | `0x40` | 16-channel PWM — drives all 4 motors (8 ch) + servos (8 ch) |
| I2C-1 | ADC (PCF8591 **or** ADS7830, auto-detected) | `0x48` | Battery voltage + 2 photoresistors |

I2C bus number = **1** (`/dev/i2c-1`). Enable I2C on the Pi.

The ADC chip is auto-detected at startup (`ADC.py`): reads register `0xF4`; value
`< 150` ⇒ PCF8591, else ⇒ ADS7830. Conversion differs (see §6).

---

## 2. PCA9685 PWM controller (`0x40`)

- PWM frequency: **50 Hz** (period 20 000 µs). Set once at init.
- 12-bit resolution: duty values **0–4095**.
- 25 MHz internal oscillator (used for prescale calc).
- `setServoPulse(channel, pulse_us)` → converts µs to counts via `pulse*4096/20000`.

### Channel allocation

| PCA9685 ch | Function | Notes |
|-----------|----------|-------|
| 0 | Left-Upper wheel — reverse | paired with ch1 |
| 1 | Left-Upper wheel — forward | |
| 2 | Left-Lower wheel — forward | paired with ch3 |
| 3 | Left-Lower wheel — reverse | |
| 4 | Right-Lower wheel — forward | paired with ch5 |
| 5 | Right-Lower wheel — reverse | |
| 6 | Right-Upper wheel — reverse | paired with ch7 |
| 7 | Right-Upper wheel — forward | |
| 8 | Servo 0 — **camera pan / horizontal** | direction **reversed** (see §4) |
| 9 | Servo 1 — **camera tilt / vertical** | |
| 10–15 | Servo 2–7 — spare | unused by stock code |

---

## 3. Motors (4WD)

Four DC gear motors via dual H-bridge, each wheel = a **2-channel PWM pair**
(one channel for each rotation direction; the other is held at 0).

- **API:** `setMotorModel(duty_LU, duty_LL, duty_RU, duty_RL)` — one signed duty per wheel.
- **Duty range:** clamped to **−4095 … +4095**.
  - `duty > 0` → forward channel = duty, reverse channel = 0.
  - `duty < 0` → reverse channel = |duty|, forward channel = 0.
  - `duty == 0` → **both channels = 4095** (active brake, not coast).
- Wheel order in the tuple: **Left-Upper, Left-Lower, Right-Upper, Right-Lower**
  (i.e. left-front, left-rear, right-front, right-rear).

### Reference duty values (from stock code)

| Manoeuvre | LU, LL, RU, RL |
|-----------|----------------|
| Forward (cruise) | `2000, 2000, 2000, 2000` |
| Backward | `-2000, -2000, -2000, -2000` |
| Turn left | `-500, -500, 2000, 2000` |
| Turn right | `2000, 2000, -500, -500` |
| Spin left (in place) | `-1500, -1500, 1500, 1500` |
| Spin right (in place) | `1500, 1500, -1500, -1500` |
| Slow forward | `600, 600, 600, 600` |
| Stop/brake | `0, 0, 0, 0` |

> No wheel encoders in this kit — control is **open-loop** (no odometry feedback).
> For ROS2, expect to publish velocity → duty without `odom` unless you add encoders.

---

## 4. Servos (camera gimbal)

Driven on PCA9685 channels 8–15. Stock code uses **channel 8 (pan)** and
**channel 9 (tilt)** for the camera gimbal. Init centers both to 1500 µs (≈90°).

- **API:** `setServoPwm(channel_str, angle_deg, error=10)` where `channel_str` is `'0'`..`'7'`.
- Angle range: **0–180°**. Pulse range ≈ **500–2500 µs**.
- Mapping `µs = 500 + (angle + error) / 0.09` for all channels **except**:
- Channel `'0'` (pan, PCA ch8) is **inverted**: `µs = 2500 − (angle + error) / 0.09`.
- `error` is a per-call trim offset (default 10) to compensate for servo centering.

| Logical servo | PCA ch | Axis | Direction |
|---------------|--------|------|-----------|
| `'0'` | 8 | Pan (horizontal) | inverted |
| `'1'` | 9 | Tilt (vertical) | normal |

Ultrasonic scanning sweeps the pan servo across **30° / 90° / 150°** (left/mid/right).

---

## 5. GPIO pins (BCM numbering)

| BCM pin | Component | Direction | Notes |
|---------|-----------|-----------|-------|
| **GPIO17** | Buzzer | OUT | Active-high (`1`=on, `0`=off) |
| **GPIO27** | Ultrasonic HC-SR04 — TRIG | OUT | 15 µs trigger pulse |
| **GPIO22** | Ultrasonic HC-SR04 — ECHO | IN | |
| **GPIO14** | Line-tracking IR — **left** (IR01) | IN | `True` = line detected |
| **GPIO15** | Line-tracking IR — **middle** (IR02) | IN | |
| **GPIO23** | Line-tracking IR — **right** (IR03) | IN | |
| **GPIO18** | WS2812 LED strip (DIN) | OUT (PWM0) | hardware PWM channel 0 |

> ⚠️ **GPIO14/15 are the UART TX/RX pins.** Stock code uses them as plain inputs
> for line-tracking. If you want the serial console/UART, there's a conflict.

---

## 6. Ultrasonic distance sensor (HC-SR04)

- TRIG = GPIO27, ECHO = GPIO22 (BCM).
- Trigger pulse: 150 µs high.
- Distance formula: `distance_cm = echo_pulse_seconds / 0.000058`.
- Reads **3 samples**, returns the **median** (robustness against spikes).
- Echo wait uses a software timeout counter (10000 iterations), not a wall clock.
- Obstacle-avoidance thresholds in stock code: **30 cm / 20 cm / 10 cm** decision bands.

---

## 7. Line-tracking IR sensors

Three digital IR reflectance sensors. Stock code builds a 3-bit code
`LMR = (left<<2) | (mid<<1) | right`:

| LMR (binary) | Sensors high | Stock action |
|--------------|--------------|--------------|
| `010` (2) | middle only | Forward `800×4` |
| `100` (4) | left | Gentle right correction |
| `110` (6) | left+mid | Hard right correction |
| `001` (1) | right | Gentle left correction |
| `011` (3) | mid+right | Hard left correction |
| `111` (7) | all | Stop |

---

## 8. ADC channels (`0x48`)

`recvADC(channel)` returns a voltage (0–3.3 V).

| ADC ch | Signal | Scaling in stock code |
|--------|--------|------------------------|
| 0 | Left photoresistor (LDR) | raw voltage |
| 1 | Right photoresistor (LDR) | raw voltage |
| 2 | **Battery voltage** | `recvADC(2) * 3` (×3 voltage divider) |

Conversion:
- **ADS7830:** `voltage = raw / 255 * 3.3`, channel command `0x84 | (((ch<<2)|(ch>>1))&0x07)<<4`.
- **PCF8591:** `voltage = raw / 256 * 3.3`, command `0x40 + ch`; reads 9× and takes median.

Light-follow logic uses ch0/ch1: thresholds around **2.99 V / 3.0 V** with a
**0.15 V** dead-band between left/right.

---

## 9. RGB LED strip (WS2812 / NeoPixel)

| Param | Value |
|-------|-------|
| Count | **8** LEDs |
| Data pin | GPIO18 (hardware PWM, `LED_CHANNEL=0`) |
| Signal freq | 800 kHz |
| DMA channel | 10 |
| Brightness | 255 (max) |
| Color order | `RGB` (remappable; lib supports GRB/GBR/RGB/RBG/BRG/BGR) |
| Invert | False |

`ledIndex(bitmask, R,G,B)` sets individual LEDs via an 8-bit mask.

---

## 10. Camera

- Stock `camera.py` uses **legacy `picamera`** (`PiCamera().capture('image.jpg')`).
- On Ubuntu 24.04 this **will not work** — port to **`picamera2`** + libcamera.
- For ROS2: publish `sensor_msgs/Image` (or `CompressedImage`) from a `picamera2` node,
  or use the `camera_ros` / `v4l2_camera` package.

---

## 11. Suggested ROS2 node breakdown

A practical mapping from these components to ROS2 (Jazzy) nodes/interfaces:

| Node | Subscribes / Publishes | Interface |
|------|------------------------|-----------|
| `motor_driver` | sub `cmd_vel` | `geometry_msgs/Twist` → 4-wheel duty (skid-steer mixing) |
| `servo_controller` | sub `camera_pan`, `camera_tilt` | `std_msgs/Float64` (deg) → PCA9685 ch8/9 |
| `ultrasonic` | pub `ultrasonic/range` | `sensor_msgs/Range` |
| `line_tracking` | pub `line_tracking/state` | custom or `std_msgs/UInt8` (LMR bits) |
| `adc_monitor` | pub `battery`, `light/left`, `light/right` | `sensor_msgs/BatteryState`, `std_msgs/Float32` |
| `led_strip` | sub `led/command` | custom msg (index + RGB) |
| `buzzer` | sub `buzzer` | `std_msgs/Bool` |
| `camera` | pub `image_raw` | `sensor_msgs/Image` (picamera2) |

**Shared-bus caveat:** PCA9685 (motors+servos) and the ADC all share I2C-1.
Centralize I2C access (one node owning the bus, or thread-safe locking) to avoid
contention between motor, servo, and ADC nodes.
