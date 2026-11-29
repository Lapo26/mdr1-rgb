"""Main window: effects list on the left, settings + preview of the selected effect on the right.

Effect settings are edited as a draft (shown in the preview) and only reach the box with "Aplicar".
"""
import copy
import os
import queue
import sys
import threading
import time
import tkinter as tk

from .. import APP_NAME, VERSION, config, effects, system
from . import theme, widgets as w
from .theme import px
from .tray import TrayIcon

GENERAL = "__general__"   # pseudo entry at the end of the effects list
PREVIEW_FPS = 24
PANEL_W = 520
RES_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
ICON = os.path.join(RES_DIR, "assets", "mdr1_rgb.ico")
CMD_SHOW, CMD_QUIT, CMD_EFFECT0 = 1, 2, 100


class MainWindow:
    def __init__(self, engine, settings, lock):
        self.engine, self.settings, self.lock = engine, settings, lock
        self.ui_queue = queue.Queue()   # actions from other threads, run on the Tk thread
        self.view = {}
        self.selected = settings["mode"]
        self.drafts = {}                # effect key -> edited params not applied yet
        self._save_job = None
        self._last_status = None
        self.effect_keys = list(effects.EFFECTS)

        self.root = tk.Tk()
        self.root.title(APP_NAME)
        self.root.resizable(False, False)
        if os.path.exists(ICON):
            try:
                self.root.iconbitmap(ICON)
            except tk.TclError:
                pass
        theme.init(self.root)
        self.root.protocol("WM_DELETE_WINDOW", self.hide)
        self.tray = TrayIcon("%s · %s" % (APP_NAME, effects.EFFECTS[self.selected].name),
                             ICON if os.path.exists(ICON) else None, self._tray_menu, self.ui_queue.put, CMD_SHOW,
                             on_end_session=self._end_session)
        self.tray.start()
        system.start_show_listener(lambda: self.ui_queue.put(CMD_SHOW))
        self.build()
        self._pump_queue()
        self._animate()

    # ---------------------------------------------------------------- state
    def snapshot(self):
        return self.engine.snapshot()

    def _schedule_save(self):
        if self._save_job:
            self.root.after_cancel(self._save_job)
        self._save_job = self.root.after(400, lambda: config.save(self.snapshot()))

    def update(self, **changes):
        with self.lock:
            before = {k: self.settings.get(k) for k in changes}
            self.settings.update(changes)
        self._schedule_save()
        if "autostart" in changes and changes["autostart"] != before["autostart"]:
            threading.Thread(target=system.set_autostart, args=(changes["autostart"],), daemon=True).start()
        if "mode" in changes:
            self.tray.set_tooltip("%s · %s" % (APP_NAME, effects.EFFECTS[changes["mode"]].name))
            self._refresh_list()
            if self.view.get("panel_key") in (changes["mode"], before["mode"]):
                self.build_panel()
        if "theme" in changes and changes["theme"] != before["theme"]:
            self.root.after(10, self.build)

    def saved_params(self, key):
        return self.snapshot()["effects"][key]

    def draft(self, key):
        """Params being edited for `key` (starts as a copy of the saved ones)."""
        if key not in self.drafts:
            self.drafts[key] = self.saved_params(key)
        return self.drafts[key]

    def update_param(self, effect_key, **changes):
        self.draft(effect_key).update(changes)
        self._refresh_actions()

    def apply(self, key):
        """Save the draft of `key` and make it the active effect."""
        params = self.drafts.pop(key, None)
        if params is not None:
            with self.lock:
                self.settings["effects"][key] = copy.deepcopy(params)
        self.update(mode=key)   # saves, refreshes the list and rebuilds the panel

    def discard(self, key):
        self.drafts.pop(key, None)
        self.build_panel()

    # ---------------------------------------------------------------- layout
    def build(self):
        for child in self.root.winfo_children():
            if not isinstance(child, tk.Toplevel):
                child.destroy()
        t = theme.pick(self.snapshot()["theme"])
        self.view = {"t": t}
        self._last_status = None
        self.root.configure(bg=t["bg"])
        theme.dark_title_bar(self.root, t["name"] == "dark")
        wrap = tk.Frame(self.root, bg=t["bg"], padx=px(22), pady=px(18))
        wrap.pack(fill="both", expand=True)

        head = tk.Frame(wrap, bg=t["bg"])
        head.pack(fill="x")
        w.Logo(head, t).pack(side="left")
        titles = tk.Frame(head, bg=t["bg"])
        titles.pack(side="left", padx=px(12))
        w.label(titles, t, APP_NAME, size=17, bold=True, bg="bg", display=True).pack(anchor="w")
        self.view["subtitle"] = w.label(titles, t, "HIKSEMI MDR1", size=9, color="muted", bg="bg")
        self.view["subtitle"].pack(anchor="w")
        w.Button(head, t, "Salir", self.quit, kind="danger", bg="bg").pack(side="right")
        w.Button(head, t, "Ocultar", self.hide, bg="bg").pack(side="right", padx=px(8))
        self.view["pill"] = w.StatusPill(head, t, width=300)
        self.view["pill"].pack(side="right", padx=px(8))

        body = tk.Frame(wrap, bg=t["bg"])
        body.pack(fill="both", expand=True, pady=(px(16), 0))
        lst = w.Card(body, t, title="EFECTOS")
        lst.pack(side="left", fill="y", padx=(0, px(12)))
        scroller = w.ScrollList(lst.body, t, width=292, height=520)
        scroller.pack(anchor="w")
        self.view["scroller"] = scroller
        self.view["items"] = {}
        category = None
        for key, eff in effects.EFFECTS.items():
            if eff.category != category:
                category = eff.category
                w.label(scroller.inner, t, category.upper(), size=8, color="muted", bold=True).pack(
                    anchor="w", padx=px(4), pady=(px(10) if self.view["items"] else 0, px(3)))
            item = w.ListItem(scroller.inner, t, eff.name, eff.description, lambda k=key: self.select(k), width=290)
            item.pack(anchor="w", pady=px(1))
            self.view["items"][key] = item
        w.Divider(lst.body, t).pack(fill="x", pady=px(8))
        general = w.ListItem(lst.body, t, "Ajustes generales", "Inicio, alerta, tema", lambda: self.select(GENERAL),
                             width=290, icon="⚙")
        general.pack(anchor="w")
        self.view["items"][GENERAL] = general
        self.view["panel"] = w.Card(body, t)
        self.view["panel"].pack(side="left", fill="both", expand=True)
        self._refresh_list()
        self.build_panel()
        if self.selected in effects.EFFECTS:
            self.root.after(50, lambda: scroller.see(self.view["items"][self.selected]))

    def _refresh_list(self):
        mode = self.snapshot()["mode"]
        for key, item in self.view["items"].items():
            item.set_selected(key == self.selected)
            item.set_active(key == mode)

    def select(self, key):
        self.selected = key
        self._refresh_list()
        self.build_panel()

    def build_panel(self):
        t = self.view["t"]
        panel = self.view["panel"].body
        for child in panel.winfo_children():
            child.destroy()
        self.view.pop("preview", None)
        key = self.selected
        self.view["panel_key"] = key
        self.view["meters"] = {}
        self.view.pop("actions", None)
        if key == GENERAL:
            self._build_general(panel, t)
            return
        eff = effects.EFFECTS[key]

        top = tk.Frame(panel, bg=t["card"])
        top.pack(fill="x")
        names = tk.Frame(top, bg=t["card"])
        names.pack(side="left")
        w.label(names, t, eff.name, size=14, bold=True, display=True).pack(anchor="w")
        w.label(names, t, eff.description, size=9, color="muted").pack(anchor="w")
        p = self.draft(key)
        self.view["actions"] = tk.Frame(top, bg=t["card"])
        self.view["actions"].pack(side="right")
        self.view["actions_state"] = None
        self._refresh_actions()

        w.label(panel, t, "VISTA PREVIA", size=8, color="muted", bold=True).pack(anchor="w", pady=(px(14), px(4)))
        self.view["preview"] = w.LightBar(panel, t, n=effects.N, width=PANEL_W, height=110)
        self.view["preview"].pack(anchor="w")
        self.view["preview_key"] = key
        if eff.category == "De la caja":
            w.label(panel, t, "Lo ejecuta la propia caja: sigue funcionando sin la app y se guarda en ella. "
                    "La vista previa es aproximada.", size=8, color="muted").pack(anchor="w", pady=(px(6), 0))
        controls = tk.Frame(panel, bg=t["card"])
        controls.pack(fill="x", pady=(px(10), 0))
        specs = eff.controls_for(p)
        if not specs:
            w.label(controls, t, "Este efecto no tiene opciones.", size=10, color="muted").pack(anchor="w")
        for spec in specs:
            self._control(controls, t, key, p, spec)
        self.view["meters"] = {}
        for name in sorted(eff.needs(p)):
            text = "Nivel del micrófono" if name == "mic" else "Nivel del sonido de la PC"
            meter = w.Meter(panel, t, text, width=PANEL_W)
            meter.pack(anchor="w", pady=(px(12), 0))
            self.view["meters"][name] = (meter, eff, key)
        if "mic" in eff.needs(p):
            w.label(panel, t, "El micrófono se usa solo mientras este efecto está en uso o esta pantalla está "
                    "abierta. No se graba nada.", size=8, color="muted").pack(anchor="w", pady=(px(2), 0))

    def _refresh_actions(self):
        """Top-right of the panel: '● En uso', or Aplicar / Descartar when there is something to apply."""
        key = self.view.get("panel_key")
        frame = self.view.get("actions")
        if key in (None, GENERAL) or frame is None or not frame.winfo_exists():
            return
        active = self.snapshot()["mode"] == key
        dirty = key in self.drafts and self.drafts[key] != self.saved_params(key)
        state = (active, dirty)
        if state == self.view.get("actions_state"):
            return
        self.view["actions_state"] = state
        t = self.view["t"]
        for child in frame.winfo_children():
            child.destroy()
        if active and not dirty:
            w.label(frame, t, "● En uso", size=9, color="ok", bold=True).pack(side="right")
            return
        w.Button(frame, t, "Aplicar", lambda: self.apply(key), kind="primary").pack(side="right")
        if dirty:
            w.Button(frame, t, "Descartar", lambda: self.discard(key)).pack(side="right", padx=(0, px(8)))
            w.label(frame, t, "Cambios sin aplicar", size=9, color="warn").pack(side="right", padx=(0, px(10)))

    def _control(self, parent, t, key, p, spec):
        kind, param = spec[0], spec[1]
        set_param = lambda name: (lambda v: self.update_param(key, **{name: v}))  # noqa: E731
        rebuild = kind in ("toggle", "choice") and len(spec) > 4 and spec[4] is True  # other controls depend on it
        if kind == "color":
            w.Swatch(parent, t, spec[2], p[param], set_param(param), width=PANEL_W).pack(anchor="w", pady=px(1))
        elif kind == "gradient":
            w.GradientRow(parent, t, spec[2], spec[3], p[param], p[param + "2"],
                          lambda c1, c2: self.update_param(key, **{param: c1, param + "2": c2}),
                          effects.gradient_bar, reverse=spec[4], width=PANEL_W).pack(anchor="w", pady=px(2))
        elif kind == "slider":
            w.Slider(parent, t, spec[2], spec[3], spec[4], p[param], set_param(param), fmt=spec[5],
                     width=PANEL_W).pack(anchor="w", pady=(px(4), 0))
        elif kind == "toggle":
            def on_toggle(v):
                self.update_param(key, **{param: v})
                if rebuild:
                    self.root.after(160, self.build_panel)  # after the switch animation
            w.Toggle(parent, t, spec[2], p[param], on_toggle, sub=spec[3], width=PANEL_W).pack(anchor="w", pady=px(2))
        elif kind == "choice":
            w.label(parent, t, spec[2], size=10).pack(anchor="w", pady=(px(8), px(4)))

            def on_choice(v):
                self.update_param(key, **{param: v})
                if rebuild:
                    self.root.after(10, self.build_panel)
            w.Segmented(parent, t, spec[3], p[param], on_choice, width=PANEL_W).pack(anchor="w", pady=(0, px(4)))
        elif kind == "leds":
            w.LedColorsRow(parent, t, spec[2], [p["%s%d" % (param, i + 1)] for i in range(effects.N)],
                           lambda i, v: self.update_param(key, **{"%s%d" % (param, i + 1): v}),
                           width=PANEL_W).pack(anchor="w", pady=px(4))

    def _build_general(self, panel, t):
        s = self.snapshot()
        w.label(panel, t, "Ajustes generales", size=14, bold=True, display=True).pack(anchor="w")
        w.label(panel, t, "Se aplican a toda la app", size=9, color="muted").pack(anchor="w", pady=(0, px(10)))
        w.Toggle(panel, t, "Iniciar con Windows", s["autostart"], lambda v: self.update(autostart=v),
                 sub="Arranca oculta en la bandeja del sistema, sin pedir permisos", width=PANEL_W).pack(anchor="w")
        w.Toggle(panel, t, "Cerrar HIKSEMI RGB si se abre", s["kill_hiksemi"], lambda v: self.update(kill_hiksemi=v),
                 sub="Evita que los dos programas se peleen por la luz", width=PANEL_W).pack(anchor="w")

        w.Divider(panel, t).pack(fill="x", pady=px(10))
        w.Toggle(panel, t, "Alerta de disco lleno", s["alert_enabled"],
                 lambda v: (self.update(alert_enabled=v), self.root.after(160, self.build_panel)),
                 sub="Destella cada 10 s cuando la caja pasa el porcentaje elegido", width=PANEL_W).pack(anchor="w")
        if s["alert_enabled"]:
            w.Slider(panel, t, "Avisar a partir de", 50, 99, s["alert_pct"], lambda v: self.update(alert_pct=v),
                     fmt="{}% ocupado", width=PANEL_W).pack(anchor="w")
            w.Swatch(panel, t, "Color de la alerta", s["alert_color"], lambda c: self.update(alert_color=c),
                     width=PANEL_W).pack(anchor="w")

        w.Divider(panel, t).pack(fill="x", pady=px(10))
        w.label(panel, t, "Luz al cerrar la app o apagar Windows", size=10).pack(anchor="w")
        w.label(panel, t, "Parecido al efecto: si la caja tiene uno similar lo usa (KITT, Arcoíris, Patrullero); si no, "
                "una imagen fija (en Lectura / Escritura, el nivel de llenado). Los efectos de la caja siguen solos.",
                size=8, color="muted",
                wraplength=px(PANEL_W), justify="left").pack(anchor="w", pady=(0, px(4)))
        w.Segmented(panel, t, [("frame", "Parecido al efecto"), ("static", "Colores de Estático"),
                               ("off", "Apagada")], s["exit_light"],
                    lambda v: self.update(exit_light=v), width=PANEL_W).pack(anchor="w")

        w.Toggle(panel, t, "Guardar la luz en la caja", s["save_light"], lambda v: self.update(save_light=v),
                 sub="La recuerda aunque la desconectes o la uses en otra PC sin la app", width=PANEL_W).pack(
            anchor="w", pady=(px(8), 0))

        w.Divider(panel, t).pack(fill="x", pady=px(10))
        w.label(panel, t, "Tema", size=10).pack(anchor="w", pady=(0, px(4)))
        w.Segmented(panel, t, [("system", "Sistema"), ("dark", "Oscuro"), ("light", "Claro")], s["theme"],
                    lambda v: self.update(theme=v), width=PANEL_W).pack(anchor="w")
        w.label(panel, t, "%s v%s  ·  configuración en %s" % (APP_NAME, VERSION, config.SETTINGS_FILE), size=8,
                color="muted").pack(anchor="w", pady=(px(14), 0))

    # ---------------------------------------------------------------- window / tray
    def hide(self):
        """Hide to the tray; changes that were not applied are dropped."""
        self.root.withdraw()
        if self.drafts:
            self.drafts.clear()
            self.build_panel()

    def show(self):
        self.root.deiconify()
        self.root.lift()
        self.root.attributes("-topmost", True)
        self.root.after(200, lambda: self.root.attributes("-topmost", False))

    def quit(self):
        config.save(self.snapshot())
        self.engine.stop_event.set()
        self.engine.join(timeout=3)
        self.tray.stop()
        self.root.destroy()

    def _end_session(self):
        """Windows is shutting down or signing out (tray thread): save and leave the box with its exit light."""
        config.save(self.snapshot())
        self.engine.stop_event.set()
        self.engine.join(timeout=3)

    def _tray_menu(self):
        current = self.snapshot()["mode"]
        items = [(CMD_SHOW, "Mostrar ventana", False), None]
        items += [(CMD_EFFECT0 + i, effects.EFFECTS[k].name, k == current) for i, k in enumerate(self.effect_keys)]
        return items + [None, (CMD_QUIT, "Salir", False)]

    def _pump_queue(self):
        while True:
            try:
                cmd = self.ui_queue.get_nowait()
            except queue.Empty:
                break
            if cmd == CMD_SHOW:
                self.show()
            elif cmd == CMD_QUIT:
                self.quit()
                return
            elif cmd >= CMD_EFFECT0:
                self.update(mode=self.effect_keys[cmd - CMD_EFFECT0])
        self.root.after(100, self._pump_queue)

    # ---------------------------------------------------------------- preview + status (only while visible)
    def _animate(self):
        e = self.engine
        visible = self.root.state() not in ("withdrawn", "iconic") and "pill" in self.view
        meters = self.view.get("meters", {}) if visible else {}
        e.monitor = set(meters)   # live input levels for the meters, only while they are on screen
        if not visible:
            self.root.after(250, self._animate)
            return
        levels = getattr(e, "levels", {})
        for name, (meter, eff, key) in meters.items():
            sub = getattr(e, "mic_name", "") if name == "mic" else None
            meter.set(levels.get(name, 0.0), eff.input_marker(self.draft(key), name, levels), sub or None)
        if "preview" in self.view:
            key = self.view["preview_key"]
            p = self.draft(key)
            colors = effects.EFFECTS[key].preview(time.monotonic(), p, e.used or 0.62)
            self.view["preview"].set_colors([effects.scale(c, p["brightness"] / 100) for c in colors])
        status = (e.connected, e.status, tuple(e.letters), round(e.used, 3))
        if status != self._last_status:
            self._last_status = status
            if e.connected:
                self.view["pill"].set(e.status, "warn" if e.status.startswith("¡") else "ok")
                drives = ", ".join("%s:" % x for x in e.letters) or "sin unidad"
                self.view["subtitle"].configure(text="HIKSEMI MDR1  ·  %s  ·  %.0f%% ocupado" % (drives, e.used * 100))
            else:
                self.view["pill"].set(e.status, "warn")
                self.view["subtitle"].configure(text="HIKSEMI MDR1")
        self.root.after(1000 // PREVIEW_FPS, self._animate)

    def run(self, hidden=False):
        if hidden:
            self.root.withdraw()
        self.root.mainloop()
