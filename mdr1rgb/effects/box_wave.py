"""Onda de colores. One of the box's own effects: it keeps running, and can be saved in the box, without the app."""
import math

from .base import HardwareEffect, N, RAINBOW6, SPEED, box_speed, hsv, scale


class BoxWave(HardwareEffect):
    key, name, description = "box_wave", "Onda de colores", "Una onda de colores que avanza"
    category, order = "De la caja", 70
    params = {"speed": 5}
    controls = [SPEED]
    MODE = 11

    def hw(self, p):  # the box picks its own colors in this effect
        return self.MODE, list(RAINBOW6), box_speed(p)

    def preview(self, t, p, used):  # approximation of what the box shows
        period = 2 + box_speed(p)
        return [scale(hsv(t / period / 2 + i * 0.08), 0.55 + 0.45 * math.sin(2 * math.pi * (t / period - i / N)))
                for i in range(N)]
