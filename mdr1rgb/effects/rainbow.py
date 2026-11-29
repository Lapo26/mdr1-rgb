from .base import BRIGHTNESS, N, RAINBOW6, SPEED, AnimatedEffect, box_speed, hsv


class Rainbow(AnimatedEffect):
    key, name, description = "rainbow", "Arcoíris", "Colores que recorren la barra"
    category, order = "Animados", 10
    params = {"speed": 5, "spread": 5}
    controls = [BRIGHTNESS, SPEED, ("slider", "spread", "Ancho del arcoíris", 1, 10, "{}")]

    def render(self, ctx, p):
        period = 8.0 - p["speed"] * 0.65          # seconds per full turn of the color wheel
        width = p["spread"] / 10                  # fraction of the wheel across the bar
        base = ctx.now / period
        return [hsv(base + width * i / N) for i in range(N)], 1 / 30

    def box_version(self, p):  # the box's own moving rainbow
        return 5, list(RAINBOW6), box_speed(p)
