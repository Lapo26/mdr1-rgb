"""Degradés que cambian. One of the box's own effects: it keeps running, and can be saved in the box, without the app."""
from .base import HardwareEffect, N, RAINBOW6, SPEED, box_speed, hsv


class BoxRainbowPulse(HardwareEffect):
    key, name, description = "box_rainbow_pulse", "Degradés que cambian", "Un degradé de dos colores que cambia cada tanto"
    category, order = "De la caja", 80
    params = {"speed": 5}
    controls = [SPEED]
    MODE = 12

    def hw(self, p):
        return self.MODE, list(RAINBOW6), box_speed(p)  # the box uses its own colors here

    def preview(self, t, p, used):  # based on a video of the box at the default speed
        k = int(t / (1.4 + box_speed(p) * 0.45))     # a new gradient every ~2.3 s
        a = k * 0.37
        return [hsv(a + 0.25 * i / (N - 1)) for i in range(N)]
