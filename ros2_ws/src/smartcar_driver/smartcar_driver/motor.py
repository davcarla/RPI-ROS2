"""4WD motor control for the Freenove SmartCar.

Each wheel is a 2-channel PWM pair on the PCA9685 (forward/reverse). See
HARDWARE.md §2-3 for the channel map and duty semantics.

Wheel order everywhere is: Left-Upper, Left-Lower, Right-Upper, Right-Lower
(left-front, left-rear, right-front, right-rear).
"""

from .pca9685 import PCA9685

DUTY_MAX = 4095

# (forward_channel, reverse_channel) for each wheel, from Motor.py
_WHEELS = {
    'left_upper': (1, 0),
    'left_lower': (2, 3),
    'right_upper': (7, 6),
    'right_lower': (5, 4),
}


def _clamp(duty):
    return max(-DUTY_MAX, min(DUTY_MAX, int(duty)))


class Motor:
    """Drives the four wheels via a PCA9685."""

    def __init__(self, address=0x40, busnum=1, pwm_freq=50, simulate=False, logger=None):
        self.pwm = PCA9685(address=address, busnum=busnum, simulate=simulate, logger=logger)
        self.pwm.set_pwm_freq(pwm_freq)

    def _set_wheel(self, name, duty):
        fwd, rev = _WHEELS[name]
        if duty > 0:
            self.pwm.set_motor_pwm(rev, 0)
            self.pwm.set_motor_pwm(fwd, duty)
        elif duty < 0:
            self.pwm.set_motor_pwm(fwd, 0)
            self.pwm.set_motor_pwm(rev, abs(duty))
        else:
            # duty == 0 -> active brake (both channels high), matches stock code
            self.pwm.set_motor_pwm(fwd, DUTY_MAX)
            self.pwm.set_motor_pwm(rev, DUTY_MAX)

    def set_model(self, lu, ll, ru, rl):
        """Set signed duty (-4095..4095) per wheel."""
        self._set_wheel('left_upper', _clamp(lu))
        self._set_wheel('left_lower', _clamp(ll))
        self._set_wheel('right_upper', _clamp(ru))
        self._set_wheel('right_lower', _clamp(rl))

    def set_side(self, left_duty, right_duty):
        """Convenience for skid-steer: same duty for both wheels on each side."""
        self.set_model(left_duty, left_duty, right_duty, right_duty)

    def stop(self):
        self.set_model(0, 0, 0, 0)

    def close(self):
        self.stop()
        self.pwm.close()
