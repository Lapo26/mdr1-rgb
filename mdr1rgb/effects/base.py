"""Building blocks shared by all effects: color helpers, the frame context and the Effect classes.

Writing a new effect:
  1. Create a module in this package with a subclass of HardwareEffect or AnimatedEffect.
  2. Fill in key/name/description/category/order, `params` (defaults) and `controls` (settings panel).
  3. Add the module to EFFECT_MODULES in __init__.py.
The window, the settings validation and the engine pick it up from there.
"""
import colorsys
import math

N = 6  # LEDs that light up on this box (its first LED is dead and hidden from the app)

# --------------------------------------------------------------------------- colors


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def scale(c, k):
    return tuple(max(0, min(255, round(v * k))) for v in c)


def mix(a, b, k):
    """Blend color a towards b by k (0..1)."""
    return tuple(round(x + (y - x) * k) for x, y in zip(a, b))


def mix_max(a, b):
    return tuple(max(x, y) for x, y in zip(a, b))


def lerp(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def gradient(c1, c2, t):
    """Blend two '#rrggbb' colors through the hue wheel (green -> red passes through yellow, not brown)."""
    a = colorsys.rgb_to_hsv(*(v / 255 for v in hex_rgb(c1)))
    b = colorsys.rgb_to_hsv(*(v / 255 for v in hex_rgb(c2)))
    if a[1] < 0.05 or a[2] < 0.05:  # grey/black end: borrow the other hue
        a = (b[0], a[1], a[2])
    if b[1] < 0.05 or b[2] < 0.05:
        b = (a[0], b[1], b[2])
    dh = (b[0] - a[0] + 0.5) % 1 - 0.5  # shortest way around the wheel
    rgb = colorsys.hsv_to_rgb((a[0] + dh * t) % 1, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)
    return tuple(round(v * 255) for v in rgb)


def gradient_bar(c1, c2, n=N):
    return [gradient(c1, c2, i / (n - 1)) for i in range(n)]


def hsv(h, s=1.0, v=1.0):
    return tuple(round(x * 255) for x in colorsys.hsv_to_rgb(h % 1, s, v))


def comet(pos, direction, tail=2.5, core=0.0, n=N):
    """Intensity (0..1) per LED for a light whose head is at float `pos`, moving in `direction`
    (+1 towards the last LED, -1 towards the first). `core`: LEDs behind the head kept at full power."""
    out = []
    for i in range(n):
        behind = (pos - i) * direction  # > 0: LED is behind the head
        if -0.6 < behind < 0:
            k = 1 + behind / 0.6
        elif 0 <= behind <= core:
            k = 1.0
        elif core < behind <= core + tail:
            k = (1 - (behind - core) / tail) ** 1.8
        else:
            k = 0.0
        out.append(max(0.0, min(1.0, k)))
    return out


def bar(level, colors, from_end=False):
    """Bar of `level` (0..1) across the LEDs, each LED in its own color, the last lit one partially."""
    lit = level * N
    out = [(0, 0, 0)] * N
    for rank in range(N):
        amount = max(0.0, min(1.0, lit - rank))
        i = N - 1 - rank if from_end else rank
        out[i] = scale(colors[rank], amount)
    return out


def smooth(current, target, dt, attack, release):
    """Move towards target: fast when rising (attack, 1/s), slower when falling (release, 1/s)."""
    rate = attack if target > current else release
    return current + (target - current) * min(1.0, rate * dt)


def pulse(t, period):
    return (1 - math.cos(2 * math.pi * t / period)) / 2


def box_speed(p):
    """App speed 1 (slow) .. 10 (fast) -> the box's own speed 0 (fastest) .. 4 (slowest)."""
    return max(0, min(4, round((10 - p["speed"]) * 4 / 9)))


def box_sweep(t, p, color):
    """A light crosses the bar leaving it lit, then everything fades out (modes 7 and 8)."""
    period = 1.8 + box_speed(p) * 0.4                # ~2.6 s per sweep
    u = (t % period) / period
    if u < 0.3:                                      # the head crosses, brighter and a bit whiter
        head = u / 0.3 * (N - 1)
        return [mix(color, (255, 255, 255), 0.4) if abs(i - head) < 0.6 else scale(color, 0.85) if i < head
                else (0, 0, 0) for i in range(N)]
    if u < 0.6:
        return [scale(color, 0.85 * (0.6 - u) / 0.3)] * N
    return [(0, 0, 0)] * N


def box_shine(t, p, color):
    """The whole bar lit with a brighter, whiter spot running along it (modes 9 and 10)."""
    lap = 1.0 + box_speed(p) * 0.25                  # ~1.5 s per lap
    pos = (t % lap) / lap * (N + 1) - 1
    return [mix(color, (255, 255, 255), 0.5 * max(0.0, 1 - abs(i - pos))) if abs(i - pos) < 1 else scale(color, 0.8)
            for i in range(N)]


RAINBOW6 = [(255, 0, 0), (255, 140, 0), (255, 255, 0), (0, 255, 0), (0, 120, 255), (180, 0, 255)]


# --------------------------------------------------------------------------- controls (settings panel)
# ("color", param, label)
# ("gradient", param, label, description, reverse)     uses param and param + "2"
# ("slider", param, label, lo, hi, fmt)
# ("toggle", param, label, description[, rebuild])     rebuild=True: other controls depend on it
# ("choice", param, label, [(key, text), ...][, rebuild])
# ("leds", prefix, label)                              one color per LED: prefix1 .. prefixN

BRIGHTNESS = ("slider", "brightness", "Brillo", 5, 100, "{}%")
SPEED = ("slider", "speed", "Velocidad", 1, 10, "{}")


class Context:
    """What the engine knows each frame. `state` is private scratch space for the running effect."""

    def __init__(self):
        self.now = 0.0
        self.dt = 0.0
        self.read_rate = 0.0    # bytes/s
        self.write_rate = 0.0
        self.used = 0.0         # 0..1 of the disk in use
        self.threshold = 64 * 1024
        self.audio = 0.0        # 0..1 peak of the sound the PC is playing
        self.mic = 0.0          # 0..1 microphone loudness
        self.mic_floor = 0.0    # 0..1 background noise of the microphone
        self.state = {}


class Effect:
    key = ""
    name = ""
    description = ""
    category = "Básicos"
    order = 100
    kind = "anim"            # "hw": the box runs it by itself; "anim": the app sends frames
    params = {}              # defaults; every effect also gets "brightness"
    controls = []

    def controls_for(self, p):
        """Controls to show for the current settings (override to show/hide some of them)."""
        return self.controls

    def all_controls(self):
        """Every control the effect can show (used to validate saved settings)."""
        return self.controls

    def needs(self, p):
        """Inputs the engine must provide: subset of {"audio", "mic"}."""
        return set()

    def input_marker(self, p, name, levels):
        """Level (0..1) of input `name` above which the effect reacts, drawn on the live meter; None = no mark.
        `levels` has the live values, including "mic_floor" (background noise)."""
        return None

    def preview(self, t, p, used):
        """Colors at time t for the settings preview (no real inputs)."""
        raise NotImplementedError


class HardwareEffect(Effect):
    kind = "hw"

    def hw(self, p):
        """-> (box mode number, one color for all LEDs or a list of N colors, speed 0 fastest .. 4 slowest)"""
        raise NotImplementedError


class AnimatedEffect(Effect):
    kind = "anim"

    def render(self, ctx, p):
        """-> (N colors, seconds until the next frame is needed)"""
        raise NotImplementedError

    def box_version(self, p):
        """A similar effect the box can run by itself, as (box mode, N colors, box speed), used when the app
        closes and to save in the box; None if there is none (then still() is used)."""
        return None

    def still(self, p, used, last):
        """N colors the box keeps showing by itself once the app closes. `last` is the last frame shown
        (None if none yet); returning None falls back to the Static effect's colors."""
        return last

    def simulate(self, ctx, t):
        """Fill ctx with made-up inputs for the preview (disk activity, audio, ...)."""

    def preview(self, t, p, used):
        ctx = self.__dict__.setdefault("_preview_ctx", Context())
        ctx.dt = min(0.1, max(0.0, t - ctx.now)) if ctx.now else 1 / 30
        ctx.now, ctx.used = t, used
        self.simulate(ctx, t)
        return self.render(ctx, p)[0]
