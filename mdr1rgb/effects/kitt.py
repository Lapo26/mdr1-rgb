import math

from .base import BRIGHTNESS, N, SPEED, AnimatedEffect, box_speed, comet, hex_rgb, scale


class Kitt(AnimatedEffect):
    key, name, description = "kitt", "KITT", "Barrido ida y vuelta"
    category, order = "Animados", 20
    params = {"color": "#ff0000", "speed": 5}
    controls = [("color", "color", "Color"), BRIGHTNESS, SPEED]

    @staticmethod
    def period(speed):
        """Seconds for a full sweep: 3.6 s (speed 1) .. 0.8 s (10); 5 ~ 1.8 s like the classic scanner."""
        return 3.6 * (0.8 / 3.6) ** ((speed - 1) / 9)

    def render(self, ctx, p):
        period = self.period(p["speed"])
        u = (ctx.now % period) / period
        half = u * 2 if u < 0.5 else (u - 0.5) * 2
        eased = (1 - math.cos(math.pi * half)) / 2  # slows down at both ends
        pos = eased * (N - 1) if u < 0.5 else (1 - eased) * (N - 1)
        direction = 1 if u < 0.5 else -1
        base = hex_rgb(p["color"])
        return [scale(base, k) for k in comet(pos, direction, tail=3.2, core=0.6)], 1 / 30

    def box_version(self, p):  # the box's own sweep with a trail
        return 7, [hex_rgb(p["color"])] * N, box_speed(p)
