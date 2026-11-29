"""Ciclo de colores. One of the box's own effects: it keeps running, and can be saved in the box, without the app."""
from .base import HardwareEffect, N, RAINBOW6, SPEED, box_speed, hsv


class BoxSpectrum(HardwareEffect):
    key, name, description = "box_spectrum", "Ciclo de colores", "Todos los LEDs pasan por todos los colores"
    category, order = "De la caja", 20
    params = {"speed": 5}
    controls = [SPEED]
    MODE = 4

    def hw(self, p):  # the box picks its own colors in this effect
        return self.MODE, list(RAINBOW6), box_speed(p)

    def preview(self, t, p, used):  # approximation of what the box shows
        return [hsv(t / (4 + box_speed(p) * 2))] * N
