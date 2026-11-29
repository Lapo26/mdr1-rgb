"""Arcoíris de la caja. One of the box's own effects: it keeps running, and can be saved in the box, without the app."""
from .base import HardwareEffect, N, RAINBOW6, SPEED, box_speed, hsv


class BoxRainbow(HardwareEffect):
    key, name, description = "box_rainbow", "Arcoíris de la caja", "Arcoíris que se mueve, sin la app"
    category, order = "De la caja", 30
    params = {"speed": 5}
    controls = [SPEED]
    MODE = 5

    def hw(self, p):  # the box picks its own colors in this effect
        return self.MODE, list(RAINBOW6), box_speed(p)

    def preview(self, t, p, used):  # approximation of what the box shows
        base = t / (3 + box_speed(p) * 1.5)
        return [hsv(base + i / N) for i in range(N)]
