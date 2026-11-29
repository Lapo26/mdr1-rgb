"""Effect registry. Each effect lives in its own module; add new modules to EFFECT_MODULES."""
import importlib

from .base import N, AnimatedEffect, Context, Effect, HardwareEffect, gradient_bar, hex_rgb, scale  # noqa: F401

EFFECT_MODULES = ["off", "static", "breathing", "rainbow", "kitt", "fire", "stars", "police",
                  "activity", "speedometer", "music", "canister"]
CATEGORIES = ["Básicos", "Animados", "Reactivos"]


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
