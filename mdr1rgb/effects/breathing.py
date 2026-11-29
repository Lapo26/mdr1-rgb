from .base import BRIGHTNESS, N, SPEED, HardwareEffect, box_speed, hex_rgb, pulse, scale


class Breathing(HardwareEffect):
    key, name, description = "breathing", "Respiración", "Sube y baja suave"
    category, order = "Básicos", 20
    params = {"color": "#00a0ff", "speed": 5}
    controls = [("color", "color", "Color"), BRIGHTNESS, SPEED]

    def hw(self, p):
        return 2, hex_rgb(p["color"]), box_speed(p)

    def preview(self, t, p, used):
        period = 1.5 + (10 - p["speed"]) * 0.5  # approximation of the box's own timing
        return [scale(hex_rgb(p["color"]), pulse(t, period))] * N
