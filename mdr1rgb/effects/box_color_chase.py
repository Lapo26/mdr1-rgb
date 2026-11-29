"""Persecución de colores. One of the box's own effects: it keeps running, and can be saved in the box, without the app."""
from .base import HardwareEffect, RAINBOW6, SPEED, box_shine, box_speed, hsv


class BoxColorChase(HardwareEffect):
    key, name, description = "box_color_chase", "Persecución de colores", "Como la persecución, cambiando de color de a poco"
    category, order = "De la caja", 60
    params = {"speed": 5}
    controls = [SPEED]
    MODE = 10

    def hw(self, p):
        return self.MODE, list(RAINBOW6), box_speed(p)  # the box uses its own colors here

    def preview(self, t, p, used):  # based on a video of the box at the default speed
        return box_shine(t, p, hsv(int(t / (1.6 + box_speed(p) * 0.45)) * 0.08))
