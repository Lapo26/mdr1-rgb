"""Desde los costados. One of the box's own effects: it keeps running, and can be saved in the box, without the app."""
import math

from .base import BRIGHTNESS, HardwareEffect, N, SPEED, box_speed, hex_rgb, scale


class BoxSides(HardwareEffect):
    key, name, description = "box_sides", "Desde los costados", "Ondas de brillo que van de los costados al centro"
    category, order = "De la caja", 110
    params = {"color": "#00ff40", "speed": 5}
    controls = [("color", "color", "Color"), BRIGHTNESS, SPEED]
    MODE = 22

    def hw(self, p):
        return self.MODE, hex_rgb(p["color"]), box_speed(p)

    def preview(self, t, p, used):  # based on a video of the box at the default speed
        period = 0.6 + box_speed(p) * 0.2            # ~1 s per wave
        base = hex_rgb(p["color"])
        return [scale(base, 0.55 + 0.45 * math.cos(2 * math.pi * (t / period - min(i, N - 1 - i) / 3)))
                for i in range(N)]
