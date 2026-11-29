"""Ciclo que respira. One of the box's own effects: it keeps running, and can be saved in the box, without the app."""
from .base import HardwareEffect, N, RAINBOW6, SPEED, box_speed, hsv, pulse, scale


class BoxSpectrumBreathing(HardwareEffect):
    key, name, description = "box_spectrum_breathing", "Ciclo que respira", "Cambia de color mientras sube y baja"
    category, order = "De la caja", 40
    params = {"speed": 5}
    controls = [SPEED]
    MODE = 6

    def hw(self, p):  # the box picks its own colors in this effect
        return self.MODE, list(RAINBOW6), box_speed(p)

    def preview(self, t, p, used):  # approximation of what the box shows
        period = 1.5 + box_speed(p) * 0.6
        return [scale(hsv(int(t / period) * 0.17), pulse(t, period))] * N
