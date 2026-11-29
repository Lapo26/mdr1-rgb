"""The engine: owns the box, runs the active effect, feeds it disk/audio inputs and the disk-full alert.

It runs in its own thread and never touches the UI. The window edits `settings` under `lock` and reads
`status`, `connected`, `letters` and `used`.
"""
import copy
import logging
import threading
import time

from . import effects, system
from .device import disk, mdr1

log = logging.getLogger("mdr1rgb")

REPREPARE_AFTER = 60.0   # seconds without commands after which the box needs its checks again
USAGE_EVERY = 30.0       # seconds between disk space checks
OFFICIAL_APP_EVERY = 30.0
ALERT_EVERY, ALERT_LENGTH = 10.0, 1.2  # disk-full alert: three blinks every 10 s


class Engine(threading.Thread):
    def __init__(self, settings, lock, box_factory=mdr1.MDR1.open, counters_factory=disk.DiskCounters):
        super().__init__(name="engine", daemon=True)
        self.settings, self.lock = settings, lock
        self.box_factory, self.counters_factory = box_factory, counters_factory
        self.status = "Iniciando…"
        self.connected = False
        self.used = 0.0
        self.letters = []
        self.stop_event = threading.Event()
        self.box = self.counters = None
        self.ctx = effects.Context()
        self.ctx_mode = None
        self.inputs = {}           # "audio" / "mic" -> open meter
        self.monitor = set()       # inputs the window wants to show live (set by the UI thread)
        self.levels = {"audio": 0.0, "mic": 0.0}
        self.mic_name = ""
        self.used_t = self.last_cmd = self.last_official_check = 0.0
        self.last_counts = None
        self.last_t = time.monotonic()
        self._reset_output_state()

    def _reset_output_state(self):
        self.hw_sig = None       # settings last sent as a hardware effect
        self.direct = False      # box in direct (animation) mode
        self.last_frame = None
        self.last_colors = None  # last frame an animated effect rendered (before brightness)

    def snapshot(self):
        with self.lock:
            return copy.deepcopy(self.settings)

    # -- device -----------------------------------------------------------------------------------
    def connect(self):
        self.box = self.box_factory()
        self.counters = self.counters_factory(self.box.path)
        self.letters = disk.volumes_on(self.box.path)
        self.used_t = 0.0
        self.last_counts = None
        self._reset_output_state()
        self.box.prepare()
        self.last_cmd = time.monotonic()
        self.connected = True
        log.info("conectado a %s (unidades %s)", self.box.path, ",".join(self.letters) or "-")

    def disconnect(self):
        for obj in (self.box, self.counters):
            if obj:
                try:
                    obj.close()
                except OSError:
                    pass
        self.box = self.counters = None
        self.connected = False
        self._reset_output_state()

    def send(self, fn, *args):
        """Send to the box; re-prepare after a long pause; one retry after re-preparing, then give up."""
        if time.monotonic() - self.last_cmd > REPREPARE_AFTER:
            self.box.prepare()
        try:
            fn(*args)
        except OSError as e:
            log.warning("comando rechazado, reintento tras preparar: %s", e)
            self.box.prepare()
            fn(*args)
        self.last_cmd = time.monotonic()

    # -- inputs -----------------------------------------------------------------------------------
    def _sync_inputs(self, needed):
        """Open audio/mic meters only while the active effect needs them (the mic is never left open)."""
        from . import audio
        for name in list(self.inputs):
            if name not in needed:
                self.inputs.pop(name).close()
        for name in needed:
            if name in self.inputs:
                continue
            try:
                self.inputs[name] = audio.OutputMeter() if name == "audio" else audio.MicLevel()
                log.info("entrada de %s abierta", "audio" if name == "audio" else "micrófono")
            except OSError as e:
                log.warning("no se pudo abrir la entrada %s: %s", name, e)

    def _close_inputs(self):
        for meter in self.inputs.values():
            meter.close()
        self.inputs.clear()

    def _measure_disk(self, dt):
        r, w = self.counters.read()
        if self.last_counts is None or dt <= 0:
            self.last_counts = (r, w)
            return 0.0, 0.0
        dr, dw = r - self.last_counts[0], w - self.last_counts[1]
        self.last_counts = (r, w)
        return max(0.0, dr / dt), max(0.0, dw / dt)

    # -- loop -------------------------------------------------------------------------------------
    def run(self):
        from . import audio
        audio.com_init()
        backoff = 0
        while not self.stop_event.is_set():
            if self.box is None:
                if backoff and self.stop_event.wait(backoff):
                    break
                try:
                    self.connect()
                    backoff = 0
                except mdr1.NotFound:
                    self.status = "Caja no conectada"
                    self.disconnect()
                    backoff = 3
                    continue
                except OSError as e:
                    self.status = "No se pudo abrir la caja"
                    log.warning("%s: %s", self.status, e)
                    self.disconnect()
                    backoff = 10
                    continue
            t0 = time.monotonic()
            try:
                period = self.tick()
            except OSError as e:
                # A failing command can block the disk for seconds: back off instead of hammering it.
                self.status = "La caja no respondió; reintento en 15 s"
                log.warning("error de la caja: %s", e)
                self.disconnect()
                backoff = 15
                continue
            except Exception:
                log.exception("error interno")
                self.status = "Error interno (ver registro)"
                self.disconnect()
                backoff = 15
                continue
            self.stop_event.wait(max(0.0, period - (time.monotonic() - t0)))
        self._close_inputs()
        self._hand_back_light()
        self.disconnect()

    def _hand_back_light(self):
        """On exit, leave the box running one of its own effects, so no animation stays frozen:
        hardware effects keep going; animated ones are replaced by the Static colors, or the light goes off."""
        if not self.box:
            return
        s = self.snapshot()
        eff, p = effects.EFFECTS[s["mode"]], s["effects"][s["mode"]]
        if eff.kind != "hw":
            still = eff.still(p, self.used, self.last_colors) if s["exit_light"] == "frame" else None
            if still is not None:   # a still image of the effect, in the box's own static mode
                try:
                    self.send(self.box.hw_effect, mdr1.MODE_STATIC, self._frame(still, p["brightness"]))
                except OSError:
                    pass
                return
            if s["exit_light"] == "off":
                eff, p = effects.EFFECTS["off"], s["effects"]["off"]
            else:
                eff, p = effects.EFFECTS["static"], s["effects"]["static"]
        elif not self.direct and self.hw_sig == (s["mode"], tuple(sorted(p.items()))):
            return  # already showing it (unless the disk-full alert was blinking)
        try:
            self._send_hw(eff, p)
        except OSError:
            pass

    def _send_hw(self, eff, p):
        box_mode, colors, speed = eff.hw(p)
        if not isinstance(colors, list):
            colors = [colors] * effects.N
        self.send(self.box.hw_effect, box_mode, self._frame(colors, p["brightness"]), speed)

    @staticmethod
    def _frame(colors, brightness):
        """N effect colors -> the controller's 7 slots (the dead first LED stays off)."""
        frame = [(0, 0, 0)] * mdr1.LED_COUNT
        for slot, c in zip(mdr1.WORKING_SLOTS, colors):
            frame[slot] = effects.scale(c, brightness / 100)
        return frame

    def tick(self):
        s = self.snapshot()
        now = time.monotonic()
        dt, self.last_t = now - self.last_t, now
        mode = s["mode"]
        eff = effects.EFFECTS[mode]
        p = s["effects"][mode]

        if s["kill_hiksemi"] and now - self.last_official_check > OFFICIAL_APP_EVERY:
            self.last_official_check = now
            system.close_official_app()
        if now - self.used_t > USAGE_EVERY:
            self.used = disk.used_fraction(self.letters)
            self.used_t = now

        ctx = self.ctx
        if self.ctx_mode != mode:
            ctx.state = {}
            self.ctx_mode = mode
        ctx.now, ctx.dt, ctx.used = now, dt, self.used
        ctx.read_rate, ctx.write_rate = self._measure_disk(dt)
        ctx.threshold = s["threshold_kb"] * 1024
        monitor = set(self.monitor)
        self._sync_inputs(eff.needs(p) | monitor)
        ctx.audio = self.inputs["audio"].level() if "audio" in self.inputs else 0.0
        ctx.mic = self.inputs["mic"].level() if "mic" in self.inputs else 0.0
        ctx.mic_floor = self.inputs["mic"].noise if "mic" in self.inputs else 0.0
        self.levels = {"audio": ctx.audio, "mic": ctx.mic, "mic_floor": ctx.mic_floor}
        self.mic_name = self.inputs["mic"].name if "mic" in self.inputs else ""

        # disk-full alert: overrides any effect for a moment
        if s["alert_enabled"] and self.used * 100 >= s["alert_pct"]:
            u = (now % ALERT_EVERY) / ALERT_LENGTH
            if u < 1:
                on = int(u * 6) % 2 == 0
                color = effects.hex_rgb(s["alert_color"]) if on else (0, 0, 0)
                self._show_frame([color] * effects.N, 100)
                self.status = "¡Disco casi lleno! (%.0f%%)" % (self.used * 100)
                return 1 / 30

        if eff.kind == "hw":
            sig = (mode, tuple(sorted(p.items())))
            if sig != self.hw_sig:
                self._send_hw(eff, p)
                self.hw_sig, self.direct, self.last_frame = sig, False, None
            self.status = eff.name
            # the box runs it by itself: just watch for setting changes (faster while a meter is shown)
            return 1 / 30 if monitor else 0.25

        colors, period = eff.render(ctx, p)
        self.last_colors = colors
        self._show_frame(colors, p["brightness"])
        self.status = self._describe(eff, ctx)
        return min(period, 1 / 30) if monitor else period

    def _show_frame(self, colors, brightness):
        if not self.direct:
            self.send(self.box.direct_on)
            self.direct, self.hw_sig, self.last_frame = True, None, None
        frame = self._frame(colors, brightness)
        if frame != self.last_frame:
            self.send(self.box.frame, frame)
            self.last_frame = frame

    @staticmethod
    def _describe(eff, ctx):
        if eff.key == "activity":
            parts = []
            if ctx.state.get("reading"):
                parts.append("leyendo %.0f MB/s" % (ctx.read_rate / 1e6))
            if ctx.state.get("writing"):
                parts.append("escribiendo %.0f MB/s" % (ctx.write_rate / 1e6))
            return "%s · %s" % (eff.name, ", ".join(parts) if parts else "en reposo")
        if eff.key == "speedometer":
            return "%s · %.0f MB/s" % (eff.name, (ctx.read_rate + ctx.write_rate) / 1e6)
        return eff.name

