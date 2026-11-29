"""Opens the window with a simulated box: no admin rights, no hardware, nothing sent anywhere.

    python tools/dev/ui_demo.py [--theme dark|light] [--effect KEY] [--shot FILE --after SECONDS]
Settings are kept in memory only (your real settings file is not touched).
"""
import argparse
import copy
import os
import sys
import threading

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

from mdr1rgb import config  # noqa: E402
from mdr1rgb.ui import window  # noqa: E402


class FakeEngine:
    def __init__(self, settings, lock):
        self.settings, self.lock = settings, lock
        self.status, self.connected, self.letters, self.used = "Simulación", True, ["E"], 0.62
        self.stop_event = threading.Event()
        self.monitor = set()
        self.mic_name = "Realtek High Definit…"

    @property
    def levels(self):  # made-up input levels for the live meters
        import math
        import time
        v = 0.45 + 0.4 * abs(math.sin(time.monotonic() * 1.3))
        return {"audio": v, "mic": v, "mic_floor": 0.4}

    def snapshot(self):
        with self.lock:
            return copy.deepcopy(self.settings)

    def join(self, timeout=None):
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--theme", default="dark")
    ap.add_argument("--effect", default="activity")
    ap.add_argument("--shot")
    ap.add_argument("--after", type=float, default=1.5)
    ap.add_argument("--set", action="append", default=[], help="effect.param=json, e.g. static.per_led=true")
    ap.add_argument("--draft", action="append", default=[], help="like --set, but as an unapplied change")
    a = ap.parse_args()
    import json
    import ctypes
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass
    settings = config.defaults()
    settings.update(theme=a.theme, autostart=False)
    if a.effect in settings["effects"]:
        settings["mode"] = a.effect
    for item in a.set:
        target, value = item.split("=", 1)
        eff, param = target.split(".", 1)
        if eff == "general":
            settings[param] = json.loads(value)
        else:
            settings["effects"][eff][param] = json.loads(value)
    config.save = lambda s: None  # demo: never write the real settings file
    window.system.start_show_listener = lambda cb: None
    win = window.MainWindow(FakeEngine(settings, threading.Lock()), settings, threading.Lock())
    win.selected = a.effect if a.effect else win.selected
    if a.effect == "general":
        win.selected = window.GENERAL
    for item in a.draft:
        target, value = item.split("=", 1)
        eff, param = target.split(".", 1)
        win.draft(eff)[param] = json.loads(value)
    win.build()
    if a.shot:
        from PIL import ImageGrab  # dev only
        win.root.attributes("-topmost", True)  # keep it in front of other windows for the screenshot
        win.root.lift()

        def grab():
            r = win.root
            r.update()
            x, y, w, h = r.winfo_rootx(), r.winfo_rooty(), r.winfo_width(), r.winfo_height()
            ImageGrab.grab(bbox=(x, y, x + w, y + h), all_screens=True).save(a.shot)
            win.tray.stop()
            r.destroy()
        win.root.after(int(a.after * 1000), grab)
    win.run()


if __name__ == "__main__":
    main()
