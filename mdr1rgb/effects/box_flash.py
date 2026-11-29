"""Flashing in one color. One of the box's own effects: it keeps running, and can be saved in the box, without the app."""
from .base import BRIGHTNESS, N, SPEED, HardwareEffect, box_speed, hex_rgb


class BoxFlash(HardwareEffect):
    key, name, description = "box_flash", "Destello", "Parpadea en el color elegido"
    category, order = "De la caja", 10
    params = {"color": "#ffffff", "speed": 5}
    controls = [("color", "color", "Color"), BRIGHTNESS, SPEED]
    MODE = 3

    def hw(self, p):
        return self.MODE, hex_rgb(p["color"]), box_speed(p)

    def preview(self, t, p, used):  # approximation of what the box shows
        period = 0.4 + box_speed(p) * 0.25
        on = (t % period) < period / 2
        return [hex_rgb(p["color"]) if on else (0, 0, 0)] * N
