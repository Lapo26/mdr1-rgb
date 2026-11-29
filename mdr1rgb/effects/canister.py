import math

from .base import BRIGHTNESS, N, SPEED, AnimatedEffect, hex_rgb, mix_max, scale, smooth

SOURCES = [("auto", "Automático"), ("disk", "Disco"), ("mic", "Micrófono")]
COLOR = ("color", "color", "Color del líquido")


class ScreamCanister(AnimatedEffect):
    key, name, description = "canister", "Canister de gritos", "Se llena, burbujea y ¡lleno!"
    category, order = "Reactivos", 40
    params = {"color": "#ff1500", "speed": 5, "source": "auto", "mic_db": 42}
    SOURCE = ("choice", "source", "Se llena con", SOURCES, True)
    SENS = ("slider", "mic_db", "Se llena con (sobre el ruido ambiente; menos = más sensible)", 15, 60, "+{} dB")
    FLASH, DRAIN = 1.2, 0.8   # seconds
    BYTES_PER_FILL = 256 * 1024 * 1024

    def controls_for(self, p):
        ctl = [COLOR, BRIGHTNESS, self.SOURCE]
        if p["source"] == "auto":
            ctl.append(SPEED)
        elif p["source"] == "mic":
            ctl.append(self.SENS)
        return ctl

    def all_controls(self):
        return [COLOR, BRIGHTNESS, self.SOURCE, SPEED, self.SENS]

    def needs(self, p):
        return {"mic"} if p["source"] == "mic" else set()

    @staticmethod
    def mic_full(p, floor):
        """Mic level (0..1 = -80..0 dB, so 1 dB = 1/80) that fills the canister: `mic_db` louder than the
        background noise, so it behaves the same with quiet and noisy microphones."""
        return min(0.98, floor + p["mic_db"] / 80)

    def mic_fill(self, p, mic, floor):
        """Decibel meter: background noise -> empty, `mic_db` above it -> full. The first 40 % of that range
        (talking, typing, a door) lights nothing: only real screams show up."""
        start = floor + max(6, p["mic_db"] * 0.4) / 80
        return max(0.0, min(1.0, (mic - start) / max(0.01, self.mic_full(p, floor) - start)))

    def input_marker(self, p, name, levels):
        if name == "mic" and p["source"] == "mic":
            return self.mic_full(p, levels.get("mic_floor", 0.0))
        return None

    @staticmethod
    def liquid(level, t, color):
        """Level 0..1 growing from the last LED to the first, with bubbles and a wavy surface."""
        base = hex_rgb(color)
        lit = level * N
        out = [(0, 0, 0)] * N
        for rank in range(N):
            amount = max(0.0, min(1.0, lit - rank))
            if amount <= 0:
                continue
            i = N - 1 - rank
            bubble = 0.78 + 0.22 * math.sin(t * 5.3 + i * 1.7) * math.sin(t * 3.1 + i * 0.9)
            if amount < 1:  # surface: wobbles
                amount *= 0.7 + 0.3 * math.sin(t * 9 + i)
            out[i] = scale(base, amount * bubble)
        return out

    def flash(self, u, t, color):
        """u: 0..1 through the flash: three bright blinks."""
        if int(u * 6) % 2 == 0:
            return [mix_max(hex_rgb(color), (255, 255, 200))] * N
        return self.liquid(1.0, t, color)

    def render(self, ctx, p):
        st = ctx.state
        if p["source"] == "auto":
            fill = 8.0 - p["speed"] * 0.6
            u = ctx.now % (fill + self.FLASH + self.DRAIN)
            if u < fill:
                return self.liquid(u / fill, ctx.now, p["color"]), 1 / 30
            if u < fill + self.FLASH:
                return self.flash((u - fill) / self.FLASH, ctx.now, p["color"]), 1 / 30
            return self.liquid(1 - (u - fill - self.FLASH) / self.DRAIN, ctx.now, p["color"]), 1 / 30
        if ctx.now < st.get("flash_until", 0.0):
            return self.flash(1 - (st["flash_until"] - ctx.now) / self.FLASH, ctx.now, p["color"]), 1 / 30
        level = st.get("level", 0.0)
        if p["source"] == "mic":
            # follows the scream like a decibel meter: rises at once, falls back like liquid draining
            level = smooth(level, self.mic_fill(p, ctx.mic, ctx.mic_floor), ctx.dt, 25.0, 3.0)
            if level < 0.5:
                st["armed"] = True
            if level >= 0.97 and st.get("armed", True):
                st["flash_until"], st["armed"] = ctx.now + self.FLASH, False
            st["level"] = level
            return self.liquid(level, ctx.now, p["color"]), 1 / 30
        level += ctx.write_rate * ctx.dt / self.BYTES_PER_FILL
        level = max(0.0, level - 0.05 * ctx.dt)  # slowly evaporates
        if level >= 1:
            st["flash_until"] = ctx.now + self.FLASH
            level = 0.0
        st["level"] = level
        return self.liquid(level, ctx.now, p["color"]), 1 / 30

    def simulate(self, ctx, t):  # preview: bursts of noise / writes
        burst = 1.0 if (t % 3) < 1.6 else 0.0
        u = t % 3.0   # a scream that swells, peaks and fades
        ctx.mic_floor = 0.2
        ctx.mic = 0.2 + (0.45 * math.sin(math.pi * u / 1.6) ** 1.5 if u < 1.6 else 0.0)
        ctx.write_rate = 400e6 * burst
