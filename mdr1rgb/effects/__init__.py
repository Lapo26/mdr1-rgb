"""Effect registry. Each effect lives in its own module; add new modules to EFFECT_MODULES."""
import importlib

from .base import N, AnimatedEffect, Context, Effect, HardwareEffect, gradient_bar, hex_rgb, scale  # noqa: F401

EFFECT_MODULES = ["off", "static", "breathing",
                  "box_flash", "box_spectrum", "box_rainbow", "box_spectrum_breathing", "box_trail", "box_color_trail",
                  "box_chase", "box_color_chase", "box_wave", "box_rainbow_pulse", "box_flicker",
                  "box_carousel", "box_sides", "box_rainbow_alt", "box_color_shift",
                  "rainbow", "kitt", "fire", "stars", "police",
                  "activity", "speedometer", "music", "canister"]
# "De la caja": effects the box runs by itself (they keep going and can be saved in the box without the app)
CATEGORIES = ["Básicos", "De la caja", "Animados", "Reactivos"]


def _load():
    found = []
    for name in EFFECT_MODULES:
        module = importlib.import_module("." + name, __name__)
        for obj in vars(module).values():
            if isinstance(obj, type) and issubclass(obj, Effect) and obj.__module__ == module.__name__ and obj.key:
                inst = obj()
                inst.params = dict({"brightness": 100}, **obj.params)
                found.append(inst)
    found.sort(key=lambda e: (CATEGORIES.index(e.category), e.order))
    keys = [e.key for e in found]
    if len(keys) != len(set(keys)):
        raise RuntimeError("duplicate effect key")
    return {e.key: e for e in found}


EFFECTS = _load()  # key -> instance, in display order
