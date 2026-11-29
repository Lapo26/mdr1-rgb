"""Parpadeo al azar. One of the box's own effects: it keeps running, and can be saved in the box, without the app."""
import random

from .base import HardwareEffect, N, RAINBOW6, SPEED, box_speed


class BoxFlicker(HardwareEffect):
    key, name, description = "box_flicker", "Parpadeo al azar", "LEDs que titilan al azar"
    category, order = "De la caja", 90
    params = {"speed": 5}
    controls = [SPEED]
    MODE = 13

    def hw(self, p):  # the box picks its own colors in this effect
        return self.MODE, list(RAINBOW6), box_speed(p)

    def preview(self, t, p, used):  # approximation of what the box shows
        step = 0.08 + box_speed(p) * 0.05
        rnd = random.Random(int(t / step))   # same picture during one step: steady flicker rate
        return [RAINBOW6[i] if rnd.random() < 0.45 else (0, 0, 0) for i in range(N)]
