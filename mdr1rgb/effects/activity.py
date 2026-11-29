from .base import BRIGHTNESS, N, SPEED, AnimatedEffect, bar, comet, gradient_bar, mix_max, scale


class Activity(AnimatedEffect):
    key, name, description = "activity", "Lectura / Escritura", "Lee · escribe · nivel de llenado"
    category, order = "Reactivos", 10
    params = {"read_color": "#00c8ff", "read_color2": "#7a00ff",
              "write_color": "#ffb000", "write_color2": "#ff0040",
              "level_color": "#00ff40", "level_color2": "#ff0000", "speed": 5}
    controls = [("gradient", "read_color", "Lectura", "LED 6 → 1", True),
                ("gradient", "write_color", "Escritura", "LED 1 → 6", False),
                ("gradient", "level_color", "Nivel de llenado (en reposo)", "crece del LED 6 al 1", True),
                BRIGHTNESS, SPEED]
    HOLD = 0.6                # seconds the animation continues after the activity stops
    SPAN = N + 2.5            # the head travels past the end so its tail can leave before restarting

    def render(self, ctx, p):
        st = ctx.state
        if ctx.read_rate > ctx.threshold:
            st["last_read"] = ctx.now
        if ctx.write_rate > ctx.threshold:
            st["last_write"] = ctx.now
        reading = ctx.now - st.get("last_read", -1e9) < self.HOLD
        writing = ctx.now - st.get("last_write", -1e9) < self.HOLD
        step = ctx.dt * (4 + p["speed"] * 1.4)
        st["read_phase"] = (st.get("read_phase", 0.0) + step) % self.SPAN if reading else 0.0
        st["write_phase"] = (st.get("write_phase", 0.0) + step) % self.SPAN if writing else 0.0
        st["reading"], st["writing"] = reading, writing
        if not (reading or writing):  # idle: how full the disk is, growing from the last LED
            return bar(ctx.used, gradient_bar(p["level_color"], p["level_color2"]), from_end=True), 0.1
        out = [(0, 0, 0)] * N
        if reading:  # data leaving the disk: last LED -> first
            ks = comet((N - 1) - st["read_phase"], -1)
            cols = gradient_bar(p["read_color"], p["read_color2"])[::-1]
            out = [mix_max(o, scale(c, k)) for o, c, k in zip(out, cols, ks)]
        if writing:  # data going in: first LED -> last
            ks = comet(st["write_phase"], +1)
            cols = gradient_bar(p["write_color"], p["write_color2"])
            out = [mix_max(o, scale(c, k)) for o, c, k in zip(out, cols, ks)]
        return out, 1 / 30

    def still(self, p, used, last):  # without the app: the fill level, as when idle
        return bar(used, gradient_bar(p["level_color"], p["level_color2"]), from_end=True)

    def simulate(self, ctx, t):  # preview: 3 s reading, 3 s writing, 3 s idle
        cycle = t % 9
        ctx.read_rate = 50e6 if cycle < 3 else 0
        ctx.write_rate = 50e6 if 3 <= cycle < 6 else 0
