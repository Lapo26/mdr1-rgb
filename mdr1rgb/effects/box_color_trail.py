"""Estela de colores. One of the box's own effects: it keeps running, and can be saved in the box, without the app."""
from .base import HardwareEffect, N, RAINBOW6, SPEED, box_speed, comet, hsv, scale


class BoxColorTrail(HardwareEffect):
    key, name, description = "box_color_trail", "Estela de colores", "Una luz corre dejando estela y cambia de color"
    category, order = "De la caja", 50
    params = {"speed": 5}
    controls = [SPEED]
    MODE = 8

    def hw(self, p):  # the box picks its own colors in this effect
        return self.MODE, list(RAINBOW6), box_speed(p)

    def preview(self, t, p, used):  # approximation of what the box shows
        lap = 0.8 + box_speed(p) * 0.4
        pos = (t / lap % 1) * (N + 2.5)
        color = hsv(int(t / lap) * 0.15)
        return [scale(color, k) for k in comet(pos, +1)]
