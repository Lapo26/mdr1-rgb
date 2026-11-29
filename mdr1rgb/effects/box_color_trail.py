"""Estela de colores. One of the box's own effects: it keeps running, and can be saved in the box, without the app."""
from .base import HardwareEffect, RAINBOW6, SPEED, box_speed, box_sweep, hsv


class BoxColorTrail(HardwareEffect):
    key, name, description = "box_color_trail", "Estela de colores", "Como el barrido con estela, cambiando de color cada vez"
    category, order = "De la caja", 50
    params = {"speed": 5}
    controls = [SPEED]
    MODE = 8

    def hw(self, p):
        return self.MODE, list(RAINBOW6), box_speed(p)  # the box uses its own colors here

    def preview(self, t, p, used):  # based on a video of the box at the default speed
        period = 1.8 + box_speed(p) * 0.4
        return box_sweep(t, p, hsv(int(t / period) * 0.08))
