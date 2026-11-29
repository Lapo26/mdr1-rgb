"""Persecución. One of the box's own effects: it keeps running, and can be saved in the box, without the app."""
from .base import BRIGHTNESS, HardwareEffect, SPEED, box_shine, box_speed, hex_rgb


class BoxChase(HardwareEffect):
    key, name, description = "box_chase", "Persecución", "La barra prendida y un brillo que la recorre"
    category, order = "De la caja", 55
    params = {"color": "#00c8ff", "speed": 5}
    controls = [("color", "color", "Color"), BRIGHTNESS, SPEED]
    MODE = 9

    def hw(self, p):
        return self.MODE, hex_rgb(p["color"]), box_speed(p)

    def preview(self, t, p, used):  # based on a video of the box at the default speed
        return box_shine(t, p, hex_rgb(p["color"]))
