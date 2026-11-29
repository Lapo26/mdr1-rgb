"""Carrusel. One of the box's own effects, found beyond the documented ones (tools/dev/mode_walk.py --hidden): it keeps
running, and can be saved in the box, without the app."""
from .base import BRIGHTNESS, N, SPEED, HardwareEffect, box_speed, hex_rgb, scale


class BoxCarousel(HardwareEffect):
    key, name, description = "box_carousel", "Carrusel", "Los LEDs se prenden y apagan en ronda"
    category, order = "De la caja", 100
    params = {"color": "#00ff40", "speed": 5}
    controls = [("color", "color", "Color"), BRIGHTNESS, SPEED]
    MODE = 19

    def hw(self, p):
        return self.MODE, hex_rgb(p["color"]), box_speed(p)

    def preview(self, t, p, used):  # approximation of what the box shows
        step = 0.15 + box_speed(p) * 0.06
        k = int(t / step) % (2 * N)
        lit = k + 1 if k < N else 2 * N - k - 1   # lights up one by one, then turns off one by one
        return [scale(hex_rgb(p["color"]), 1.0 if i < lit else 0.0) for i in range(N)]
