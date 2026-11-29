"""Ciclo de colores. One of the box's own effects: it keeps running, and can be saved in the box, without the app."""
from .base import HardwareEffect, N, RAINBOW6, SPEED, box_speed, hsv


class BoxSpectrum(HardwareEffect):
    key, name, description = "box_spectrum", "Ciclo de colores", "Toda la barra pasa por todos los colores"
    category, order = "De la caja", 20
    params = {"speed": 5}
    controls = [SPEED]
    MODE = 4

    def hw(self, p):
        return self.MODE, list(RAINBOW6), box_speed(p)  # the box uses its own colors here

    def preview(self, t, p, used):  # based on a video of the box at the default speed
        period = 6 + box_speed(p) * 3                # ~12 s per turn of the color wheel
        return [hsv(t / period + i * 0.02) for i in range(N)]
