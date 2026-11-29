"""Barrido con estela. One of the box's own effects: it keeps running, and can be saved in the box, without the app."""
from .base import BRIGHTNESS, HardwareEffect, SPEED, box_speed, box_sweep, hex_rgb


class BoxTrail(HardwareEffect):
    key, name, description = "box_trail", "Barrido con estela", "Una luz cruza la barra, la deja prendida y se desvanece"
    category, order = "De la caja", 45
    params = {"color": "#ff0000", "speed": 5}
    controls = [("color", "color", "Color"), BRIGHTNESS, SPEED]
    MODE = 7

    def hw(self, p):
        return self.MODE, hex_rgb(p["color"]), box_speed(p)

    def preview(self, t, p, used):  # based on a video of the box at the default speed
        return box_sweep(t, p, hex_rgb(p["color"]))
