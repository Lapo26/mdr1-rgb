"""Persecución. One of the box's own effects: it keeps running, and can be saved in the box, without the app.
The box draws it in a single color (with a different color per LED it shows nothing)."""
from .base import BRIGHTNESS, N, SPEED, HardwareEffect, box_speed, comet, hex_rgb, scale


class BoxChase(HardwareEffect):
    key, name, description = "box_chase", "Persecución", "Una luz corre de un lado al otro"
    category, order = "De la caja", 55
    params = {"color": "#00c8ff", "speed": 5}
    controls = [("color", "color", "Color"), BRIGHTNESS, SPEED]
    MODE = 9

    def hw(self, p):
        return self.MODE, hex_rgb(p["color"]), box_speed(p)

    def preview(self, t, p, used):  # approximation of what the box shows
        lap = 0.8 + box_speed(p) * 0.4
        u = t / lap % 2
        pos, direction = (u * (N - 1), 1) if u < 1 else ((2 - u) * (N - 1), -1)
        return [scale(hex_rgb(p["color"]), k) for k in comet(pos, direction, tail=1.0)]
