"""Onda de colores. One of the box's own effects: it keeps running, and can be saved in the box, without the app."""
from .base import HardwareEffect, N, RAINBOW6, SPEED, box_speed, hsv


class BoxWave(HardwareEffect):
    key, name, description = "box_wave", "Onda de colores", "Cambia de color muy despacio, con un leve degradé"
    category, order = "De la caja", 70
    params = {"speed": 5}
    controls = [SPEED]
    MODE = 11

    def hw(self, p):
        return self.MODE, list(RAINBOW6), box_speed(p)  # the box uses its own colors here

    def preview(self, t, p, used):  # based on a video of the box at the default speed
        period = 15 + box_speed(p) * 7.5             # very slow: ~30 s per turn
        return [hsv(t / period - i * 0.015) for i in range(N)]
