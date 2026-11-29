"""Persecución de colores. One of the box's own effects: it keeps running, and can be saved in the box, without the app."""
from .base import HardwareEffect, N, RAINBOW6, SPEED, box_speed, hsv


class BoxColorChase(HardwareEffect):
    key, name, description = "box_color_chase", "Persecución de colores", "Luces que corren y cambian de color"
    category, order = "De la caja", 60
    params = {"speed": 5}
    controls = [SPEED]
    MODE = 10

    def hw(self, p):  # the box picks its own colors in this effect
        return self.MODE, list(RAINBOW6), box_speed(p)

    def preview(self, t, p, used):  # approximation of what the box shows
        step = 0.12 + box_speed(p) * 0.05
        k = int(t / step)
        color = hsv(int(k / N) * 0.15)
        return [color if (i - k) % 3 == 0 else (0, 0, 0) for i in range(N)]
