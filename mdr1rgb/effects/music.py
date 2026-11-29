import math

from .base import BRIGHTNESS, N, AnimatedEffect, gradient_bar, scale, smooth


class Music(AnimatedEffect):
    key, name, description = "music", "Música", "Se mueve con el sonido de la PC"
    category, order = "Reactivos", 30
    params = {"color": "#00e5ff", "color2": "#ff00c8", "sensitivity": 5, "center": True}
    controls = [("gradient", "color", "Colores", "bajo → alto", False),
                ("slider", "sensitivity", "Sensibilidad", 1, 10, "{}"),
                ("toggle", "center", "Desde el centro", "La barra se abre hacia los dos lados"),
                BRIGHTNESS]

    def needs(self, p):
        return {"audio"}

    def render(self, ctx, p):
        st = ctx.state
        gain = 0.6 + p["sensitivity"] * 0.3
        level = st["level"] = smooth(st.get("level", 0.0), min(1.0, ctx.audio * gain), ctx.dt,
                                     attack=25, release=4)
        cols = gradient_bar(p["color"], p["color2"])
        out = [(0, 0, 0)] * N
        if p["center"]:
            half = N // 2
            lit = level * half
            for rank in range(half):  # from the middle outwards, colored low -> high
                amount = max(0.0, min(1.0, lit - rank))
                c = scale(cols[min(N - 1, rank * 2)], amount)
                out[half - 1 - rank] = c
                out[half + rank] = c
        else:
            lit = level * N
            for i in range(N):
                out[i] = scale(cols[i], max(0.0, min(1.0, lit - i)))
        return out, 1 / 30

    def simulate(self, ctx, t):
        beat = max(0.0, math.sin(t * 2 * math.pi * 2)) ** 3  # ~120 bpm
        ctx.audio = 0.25 + 0.5 * beat + 0.15 * math.sin(t * 7.3)
