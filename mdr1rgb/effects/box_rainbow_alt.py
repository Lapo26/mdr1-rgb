"""Arcoíris alternativo. One of the box's own effects: it keeps running, and can be saved in the box, without the app."""
from .base import HardwareEffect, N, RAINBOW6, SPEED, box_speed, hsv


class BoxRainbowAlt(HardwareEffect):
    key, name, description = "box_rainbow_alt", "Arcoíris alternativo", "Pasa rápido por todos los colores, en tonos claros"
    category, order = "De la caja", 120
    params = {"speed": 5}
    controls = [SPEED]
    MODE = 20

    def hw(self, p):
        return self.MODE, list(RAINBOW6), box_speed(p)  # the box uses its own colors here

    def preview(self, t, p, used):  # based on a video of the box at the default speed
        period = 2 + box_speed(p) * 0.65             # ~3.3 s per turn
        return [hsv(t / period + i * 0.04, 0.7) for i in range(N)]
