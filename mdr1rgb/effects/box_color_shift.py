"""Cambios de color. One of the box's own effects, found beyond the documented ones (tools/dev/mode_walk.py --hidden): it keeps
running, and can be saved in the box, without the app."""
from .base import BRIGHTNESS, N, SPEED, HardwareEffect, box_speed, hex_rgb, hsv


class BoxColorShift(HardwareEffect):
    key, name, description = "box_color_shift", "Cambios de color", "Un LED queda prendido y los demás cambian de color"
    category, order = "De la caja", 130
    params = {"color": "#00ff40", "speed": 5}
    controls = [("color", "color", "Color"), BRIGHTNESS, SPEED]
    MODE = 23

    def hw(self, p):
        return self.MODE, hex_rgb(p["color"]), box_speed(p)

    def preview(self, t, p, used):  # approximation of what the box shows
        shift = hsv(t / (3 + box_speed(p)))
        return [hex_rgb(p["color"])] + [shift] * (N - 1)
