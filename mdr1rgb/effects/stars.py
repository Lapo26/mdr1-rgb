import random

from .base import BRIGHTNESS, N, SPEED, AnimatedEffect, hex_rgb, lerp


class Stars(AnimatedEffect):
    key, name, description = "stars", "Estrellas", "Destellos al azar"
    category, order = "Animados", 40
    params = {"color": "#ffffff", "background": "#001a40", "speed": 5, "density": 5}
    controls = [("color", "color", "Color de las estrellas"), ("color", "background", "Color del cielo"),
                BRIGHTNESS, SPEED, ("slider", "density", "Cantidad de estrellas", 1, 10, "{}")]

    def render(self, ctx, p):
        st = ctx.state
        glow = st.setdefault("glow", [0.0] * N)
        rising = st.setdefault("rising", [False] * N)
        rnd = st.setdefault("rnd", random.Random())
        rate = p["density"] * 0.25          # new stars per second
        fade = 0.6 + p["speed"] * 0.35      # how fast they fade (per second)
        for i in range(N):
            if glow[i] <= 0 and rnd.random() < rate * ctx.dt / N * 2:
                rising[i] = True
            if rising[i]:
                glow[i] = min(1.0, glow[i] + ctx.dt * fade * 4)
                rising[i] = glow[i] < 1.0
            else:
                glow[i] = max(0.0, glow[i] - ctx.dt * fade)
        sky, star = hex_rgb(p["background"]), hex_rgb(p["color"])
        return [lerp(sky, star, g ** 1.5) for g in glow], 1 / 30
