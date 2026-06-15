"""PCA9685 16-channel PWM controller driver.

Ported from the FreeNove SmartCar code to use ``smbus2`` (Ubuntu 24.04 friendly).
See HARDWARE.md §2 for the channel map and electrical details.

If the I2C hardware/library is unavailable (e.g. developing on a laptop), pass
``simulate=True`` to get a no-op driver that logs instead of touching the bus.
"""

import math
import time

# Register map
_MODE1 = 0x00
_PRESCALE = 0xFE
_LED0_ON_L = 0x06


class PCA9685:
    """Minimal PCA9685 driver: frequency + per-channel PWM."""

    def __init__(self, address=0x40, busnum=1, simulate=False, logger=None):
        self.address = address
        self.simulate = simulate
        self._logger = logger
        self._bus = None

        if self.simulate:
            self._log(f"PCA9685 simulate mode (addr=0x{address:02x}); no I2C writes.")
            return

        try:
            from smbus2 import SMBus
        except ImportError as exc:  # pragma: no cover - hardware path
            raise RuntimeError(
                "smbus2 not installed. `pip install smbus2` or run with simulate=True."
            ) from exc

        self._bus = SMBus(busnum)
        self._write(_MODE1, 0x00)

    def _log(self, msg):
        if self._logger is not None:
            self._logger.info(msg)

    def _write(self, reg, value):
        if self.simulate:
            return
        self._bus.write_byte_data(self.address, reg, value)

    def _read(self, reg):
        if self.simulate:
            return 0
        return self._bus.read_byte_data(self.address, reg)

    def set_pwm_freq(self, freq_hz):
        """Set PWM frequency (Hz). 50 Hz for the SmartCar motors/servos."""
        if self.simulate:
            return
        prescaleval = 25000000.0 / 4096.0 / float(freq_hz) - 1.0
        prescale = int(math.floor(prescaleval + 0.5))

        oldmode = self._read(_MODE1)
        self._write(_MODE1, (oldmode & 0x7F) | 0x10)  # sleep
        self._write(_PRESCALE, prescale)
        self._write(_MODE1, oldmode)
        time.sleep(0.005)
        self._write(_MODE1, oldmode | 0x80)  # restart

    def set_pwm(self, channel, on, off):
        """Set raw on/off counts (0-4095) for a single channel."""
        if self.simulate:
            return
        base = _LED0_ON_L + 4 * channel
        self._write(base + 0, on & 0xFF)
        self._write(base + 1, on >> 8)
        self._write(base + 2, off & 0xFF)
        self._write(base + 3, off >> 8)

    def set_motor_pwm(self, channel, duty):
        """Set a motor channel: on=0, off=duty (0-4095)."""
        self.set_pwm(channel, 0, duty)

    def set_servo_pulse(self, channel, pulse_us):
        """Set a servo pulse width in microseconds (PWM freq must be 50 Hz)."""
        counts = int(pulse_us * 4096 / 20000)  # 20000 us period at 50 Hz
        self.set_pwm(channel, 0, counts)

    def close(self):
        if self._bus is not None:
            self._bus.close()
            self._bus = None
