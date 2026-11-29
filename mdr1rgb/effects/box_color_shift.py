"""Arcoíris veloz. One of the box's own effects: it keeps running, and can be saved in the box, without the app."""
import math

from .base import HardwareEffect, N, RAINBOW6, SPEED, box_speed, hsv, scale


class BoxColorShift(HardwareEffect):
    key, name, description = "box_color_shift", "Arcoíris veloz", "Un arcoíris que corre rápido por la barra"
    category, order = "De la caja", 130
    params = {"speed": 5}
    controls = [SPEED]
    MODE = 23

    def hw(self, p):
        return self.MODE, list(RAINBOW6), box_speed(p)  # the box uses its own colors here

    def preview(self, t, p, used):  # based on a video of the box at the default speed
        k = 0.6 + 0.4 * abs(math.cos(math.pi * t / (0.6 + box_speed(p) * 0.2)))
        return [scale(hsv(t * 0.5 + i * 0.12), k) for i in range(N)]
