"""Desde los costados. One of the box's own effects, found beyond the documented ones (tools/dev/mode_walk.py --hidden): it keeps
running, and can be saved in the box, without the app."""
from .base import BRIGHTNESS, N, SPEED, HardwareEffect, box_speed, hex_rgb


class BoxSides(HardwareEffect):
    key, name, description = "box_sides", "Desde los costados", "El color avanza de los costados al centro"
    category, order = "De la caja", 110
    params = {"color": "#00ff40", "speed": 5}
    controls = [("color", "color", "Color"), BRIGHTNESS, SPEED]
    MODE = 22

    def hw(self, p):
        return self.MODE, hex_rgb(p["color"]), box_speed(p)

    def preview(self, t, p, used):  # approximation of what the box shows
        step = 0.25 + box_speed(p) * 0.1
        k = int(t / step) % (N // 2 + 2)
        color = hex_rgb(p["color"])
        return [color if min(i, N - 1 - i) < k else (0, 0, 0) for i in range(N)]
