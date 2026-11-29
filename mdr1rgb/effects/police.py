from .base import BRIGHTNESS, N, SPEED, AnimatedEffect, box_speed, hex_rgb


class Police(AnimatedEffect):
    key, name, description = "police", "Patrullero", "Rojo y azul alternados"
    category, order = "Animados", 50
    params = {"color": "#ff0000", "color2": "#0030ff", "speed": 5}
    controls = [("color", "color", "Color izquierdo"), ("color", "color2", "Color derecho"), BRIGHTNESS, SPEED]
    FLASHES = ((0.00, 0.12), (0.20, 0.32))  # double flash within each half of the cycle

    def render(self, ctx, p):
        period = 1.6 - p["speed"] * 0.1
        u = (ctx.now % period) / period
        half, v = (0, u * 2) if u < 0.5 else (1, (u - 0.5) * 2)
        on = any(a <= v < b for a, b in self.FLASHES)
        out = [(0, 0, 0)] * N
        if on:
            color = hex_rgb(p["color"] if half == 0 else p["color2"])
            side = range(0, N // 2) if half == 0 else range(N // 2, N)
            for i in side:
                out[i] = color
        return out, 1 / 30

    def box_version(self, p):  # the box's own flashing, red on one half and blue on the other
        left, right = hex_rgb(p["color"]), hex_rgb(p["color2"])
        return 3, [left] * (N // 2) + [right] * (N - N // 2), box_speed(p)
