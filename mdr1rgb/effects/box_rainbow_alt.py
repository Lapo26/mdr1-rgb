"""Arcoíris alternativo. One of the box's own effects, found beyond the documented ones (tools/dev/mode_walk.py --hidden): it keeps
running, and can be saved in the box, without the app."""
from .base import N, SPEED, HardwareEffect, box_speed, hsv


class BoxRainbowAlt(HardwareEffect):
    key, name, description = "box_rainbow_alt", "Arcoíris alternativo", "Otro arcoíris en movimiento de la caja"
    category, order = "De la caja", 120
    params = {"speed": 5}
    controls = [SPEED]
    MODE = 20

    def hw(self, p):  # the box picks its own colors; sent with one color for every LED, as when it was tested
        return self.MODE, (0, 255, 0), box_speed(p)

    def preview(self, t, p, used):  # approximation of what the box shows
        base = t / (3 + box_speed(p) * 1.5)
        return [hsv(base + (i % 2) * 0.5 + i / (2 * N)) for i in range(N)]
