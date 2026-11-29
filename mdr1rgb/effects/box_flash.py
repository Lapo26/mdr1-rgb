"""Destello. One of the box's own effects: it keeps running, and can be saved in the box, without the app."""
from .base import BRIGHTNESS, HardwareEffect, N, SPEED, box_speed, hex_rgb


class BoxFlash(HardwareEffect):
    key, name, description = "box_flash", "Destello", "Parpadea lento en el color elegido"
    category, order = "De la caja", 10
    params = {"color": "#ffffff", "speed": 5}
    controls = [("color", "color", "Color"), BRIGHTNESS, SPEED]
    MODE = 3

    def hw(self, p):
        return self.MODE, hex_rgb(p["color"]), box_speed(p)

    def preview(self, t, p, used):  # based on a video of the box at the default speed
        period = 1.4 + box_speed(p) * 0.45          # ~2.3 s at the default speed: ~1 s on, ~1.3 s off
        return [hex_rgb(p["color"]) if (t % period) < period * 0.45 else (0, 0, 0)] * N
