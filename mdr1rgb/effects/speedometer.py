import math

from .base import BRIGHTNESS, N, AnimatedEffect, bar, gradient, gradient_bar, smooth


class Speedometer(AnimatedEffect):
    key, name, description = "speedometer", "Velocímetro", "La barra crece con la velocidad"
    category, order = "Reactivos", 20
    params = {"color": "#00ff60", "color2": "#ff0000", "max_mb": 400}
    controls = [("gradient", "color", "Colores", "lento → rápido", False),
                ("slider", "max_mb", "Velocidad para la barra llena", 20, 1000, "{} MB/s"), BRIGHTNESS]

    def render(self, ctx, p):
        st = ctx.state
        rate = (ctx.read_rate + ctx.write_rate) / 1e6
        target = min(1.0, math.log1p(rate) / math.log1p(p["max_mb"])) if rate > 0.05 else 0.0
        level = st["level"] = smooth(st.get("level", 0.0), target, ctx.dt, attack=12, release=3)
        peak = st.get("peak", 0.0)
        peak = level if level > peak else max(0.0, peak - ctx.dt * 0.35)  # slowly falling peak marker
        st["peak"] = peak
        out = bar(level, gradient_bar(p["color"], p["color2"]))
        i = min(N - 1, int(peak * N))
        if peak > 0.02 and sum(out[i]) < 60:
            out[i] = gradient(p["color"], p["color2"], i / (N - 1))
        return out, (1 / 30 if level > 0.001 or peak > 0.001 else 0.1)

    def simulate(self, ctx, t):
        ctx.read_rate = max(0.0, math.sin(t * 0.9) * 0.6 + math.sin(t * 2.3) * 0.4) * 400e6
        ctx.write_rate = 0.0
