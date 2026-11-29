"""Settings: defaults, validation and storage.

The settings file lives in the user's profile and the app runs elevated, so its content is treated as
untrusted input: every value is type- and range-checked against the schema built from the effects'
controls, and anything unknown is dropped.
"""
import json
import logging
import logging.handlers
import os
import re

from . import effects

DATA_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "MDR1RGB")
SETTINGS_FILE = os.path.join(DATA_DIR, "settings.json")
LOG_FILE = os.path.join(DATA_DIR, "mdr1_rgb.log")

HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")


def _int_in(lo, hi):
    return lambda v: isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi  # bool is an int in Python

# name -> (default, validator)
GENERAL = {
    "mode": ("activity", lambda v: v in effects.EFFECTS),
    "theme": ("system", lambda v: v in ("system", "dark", "light")),
    "autostart": (True, lambda v: isinstance(v, bool)),
    "kill_hiksemi": (True, lambda v: isinstance(v, bool)),
    "threshold_kb": (64, _int_in(1, 10240)),
    "alert_enabled": (False, lambda v: isinstance(v, bool)),
    "alert_pct": (90, _int_in(50, 99)),
    "alert_color": ("#ff0000", lambda v: isinstance(v, str) and bool(HEX_COLOR.match(v))),
    "save_light": (True, lambda v: isinstance(v, bool)),   # keep the exit light in the box's own memory
    "exit_light": ("frame", lambda v: v in ("frame", "static", "off")),   # what the box shows once the app closes
}

log = logging.getLogger("mdr1rgb")


def setup_logging():
    os.makedirs(DATA_DIR, exist_ok=True)
    handler = logging.handlers.RotatingFileHandler(LOG_FILE, maxBytes=256 * 1024, backupCount=1,
                                                   encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(handler)
    log.setLevel(logging.INFO)


def _param_validators(effect):
    """Validator per parameter, derived from the effect's controls (all of them, any state)."""
    checks = {"brightness": _int_in(5, 100)}
    is_color = lambda v: isinstance(v, str) and bool(HEX_COLOR.match(v))  # noqa: E731
    for c in effect.all_controls():
        kind, name = c[0], c[1]
        if kind == "color":
            checks[name] = is_color
        elif kind == "gradient":
            checks[name] = checks[name + "2"] = is_color
        elif kind == "leds":
            for i in range(effects.N):
                checks["%s%d" % (name, i + 1)] = is_color
        elif kind == "slider":
            lo, hi = c[3], c[4]
            checks[name] = _int_in(lo, hi)
        elif kind == "toggle":
            checks[name] = lambda v: isinstance(v, bool)
        elif kind == "choice":
            keys = [k for k, _ in c[3]]
            checks[name] = lambda v, keys=keys: v in keys
    return checks


def defaults():
    s = {k: d for k, (d, _) in GENERAL.items()}
    s["effects"] = {k: dict(e.params) for k, e in effects.EFFECTS.items()}
    return s


def sanitize(raw):
    """Defaults overlaid with every valid value from `raw` (a parsed JSON object)."""
    s = defaults()
    if not isinstance(raw, dict):
        return s
    for k, (_, valid) in GENERAL.items():
        if k in raw and valid(raw[k]):
            s[k] = raw[k]
    saved = raw.get("effects")
    if isinstance(saved, dict):
        for key, eff in effects.EFFECTS.items():
            params = saved.get(key)
            if not isinstance(params, dict):
                continue
            checks = _param_validators(eff)
            for name, value in params.items():
                if name in s["effects"][key] and name in checks and checks[name](value):
                    s["effects"][key][name] = value
    return s


def load():
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            raw = json.load(f)
    except FileNotFoundError:
        return defaults()
    except (OSError, ValueError) as e:
        log.warning("configuración ilegible, uso valores por defecto: %s", e)
        return defaults()
    return sanitize(raw)


def save(settings):
    os.makedirs(DATA_DIR, exist_ok=True)
    tmp = SETTINGS_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2)
    os.replace(tmp, SETTINGS_FILE)  # atomic: never leaves a half-written file
