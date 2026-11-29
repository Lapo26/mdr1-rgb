"""Carrusel. One of the box's own effects: it keeps running, and can be saved in the box, without the app."""
from .base import BRIGHTNESS, HardwareEffect, N, SPEED, box_speed, hex_rgb, mix, scale


class BoxCarousel(HardwareEffect):
    key, name, description = "box_carousel", "Carrusel", "Brillos que van saltando por la barra"
    category, order = "De la caja", 100
    params = {"color": "#00ff40", "speed": 5}
    controls = [("color", "color", "Color"), BRIGHTNESS, SPEED]
    MODE = 19

    def hw(self, p):
        return self.MODE, hex_rgb(p["color"]), box_speed(p)

    def preview(self, t, p, used):  # based on a video of the box at the default speed
        base = hex_rgb(p["color"])
        k = int(t / (0.2 + box_speed(p) * 0.05)) % N
        return [mix(base, (255, 255, 255), 0.45) if i == k else scale(base, 0.8) for i in range(N)]
