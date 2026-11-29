"""Ciclo que respira. One of the box's own effects: it keeps running, and can be saved in the box, without the app."""
import math

from .base import HardwareEffect, N, RAINBOW6, SPEED, box_speed, hsv, scale


class BoxSpectrumBreathing(HardwareEffect):
    key, name, description = "box_spectrum_breathing", "Ciclo que respira", "Se prende y apaga suave, cambiando un poco de color cada vez"
    category, order = "De la caja", 40
    params = {"speed": 5}
    controls = [SPEED]
    MODE = 6

    def hw(self, p):
        return self.MODE, list(RAINBOW6), box_speed(p)  # the box uses its own colors here

    def preview(self, t, p, used):  # based on a video of the box at the default speed
        period = 3 + box_speed(p) * 0.65             # ~4.3 s per breath
        k = (1 - math.cos(2 * math.pi * t / period)) / 2
        return [scale(hsv(int(t / period) * 0.08), k)] * N
