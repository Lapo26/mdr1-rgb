"""Arcoíris de la caja. One of the box's own effects: it keeps running, and can be saved in the box, without the app."""
from .base import HardwareEffect, N, RAINBOW6, SPEED, box_speed, hsv


class BoxRainbow(HardwareEffect):
    key, name, description = "box_rainbow", "Arcoíris de la caja", "Un degradé de arcoíris que va cambiando"
    category, order = "De la caja", 30
    params = {"speed": 5}
    controls = [SPEED]
    MODE = 5

    def hw(self, p):
        return self.MODE, list(RAINBOW6), box_speed(p)  # the box uses its own colors here

    def preview(self, t, p, used):  # based on a video of the box at the default speed
        base = t / (3 + box_speed(p))                # ~5 s per turn; about a third of the rainbow across the bar
        return [hsv(base + 0.33 * i / (N - 1)) for i in range(N)]
