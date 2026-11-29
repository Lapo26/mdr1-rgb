"""Barrido con estela. One of the box's own effects: it keeps running, and can be saved in the box, without the app.
The box draws it in a single color (with a different color per LED it shows nothing)."""
from .base import BRIGHTNESS, N, SPEED, HardwareEffect, box_speed, comet, hex_rgb, scale


class BoxTrail(HardwareEffect):
    key, name, description = "box_trail", "Barrido con estela", "Una luz recorre la barra dejando estela"
    category, order = "De la caja", 45
    params = {"color": "#ff0000", "speed": 5}
    controls = [("color", "color", "Color"), BRIGHTNESS, SPEED]
    MODE = 7

    def hw(self, p):
        return self.MODE, hex_rgb(p["color"]), box_speed(p)

    def preview(self, t, p, used):  # approximation of what the box shows
        lap = 0.8 + box_speed(p) * 0.4
        u = t / lap % 2
        pos, direction = (u * (N - 1), 1) if u < 1 else ((2 - u) * (N - 1), -1)
        return [scale(hex_rgb(p["color"]), k) for k in comet(pos, direction, tail=3.0)]
