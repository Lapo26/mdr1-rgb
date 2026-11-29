import random

from .base import BRIGHTNESS, N, SPEED, AnimatedEffect, gradient, scale


class Fire(AnimatedEffect):
    key, name, description = "fire", "Fuego", "Llamas que titilan"
    category, order = "Animados", 30
    params = {"color": "#ff1e00", "color2": "#ffb400", "speed": 5}
    controls = [("gradient", "color", "Colores del fuego", "brasas → llamas", False), BRIGHTNESS, SPEED]

    def render(self, ctx, p):
        st = ctx.state
        heat = st.setdefault("heat", [0.5] * N)
        target = st.setdefault("target", [0.5] * N)
        rnd = st.setdefault("rnd", random.Random())
        change = 2 + p["speed"] * 1.2  # how often the flames jump (per second)
        for i in range(N):
            if rnd.random() < change * ctx.dt:
                target[i] = rnd.uniform(0.25, 1.0)
            heat[i] += (target[i] - heat[i]) * min(1.0, ctx.dt * (6 + p["speed"]))
        cols = [scale(gradient(p["color"], p["color2"], h), 0.3 + 0.7 * h) for h in heat]
        return cols, 1 / 30
