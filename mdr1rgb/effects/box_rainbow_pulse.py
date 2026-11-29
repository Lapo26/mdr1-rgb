"""Arcoíris pulsante. One of the box's own effects: it keeps running, and can be saved in the box, without the app."""
from .base import HardwareEffect, N, RAINBOW6, SPEED, box_speed, hsv, pulse, scale


class BoxRainbowPulse(HardwareEffect):
    key, name, description = "box_rainbow_pulse", "Arcoíris pulsante", "Arcoíris que late"
    category, order = "De la caja", 80
    params = {"speed": 5}
    controls = [SPEED]
    MODE = 12

    def hw(self, p):  # the box picks its own colors in this effect
        return self.MODE, list(RAINBOW6), box_speed(p)

    def preview(self, t, p, used):  # approximation of what the box shows
        k = pulse(t, 0.8 + box_speed(p) * 0.4)
        return [scale(hsv(t / 6 + i / N), k) for i in range(N)]
