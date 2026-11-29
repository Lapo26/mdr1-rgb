import threading
import unittest

from mdr1rgb import config, effects
from mdr1rgb.device import mdr1
from mdr1rgb.engine import Engine


class FakeBox:
    path = "fake"

    def __init__(self):
        self.calls = []

    def prepare(self):
        pass

    def hw_effect(self, mode, colors, speed=2, direction=0):
        self.calls.append(("hw", mode, colors))

    def direct_on(self):
        self.calls.append(("direct",))

    def frame(self, colors):
        self.calls.append(("frame", colors))


def engine_with(mode, **general):
    s = config.defaults()
    s.update(mode=mode, **general)
    e = Engine(s, threading.Lock())
    e.box = FakeBox()
    e.last_cmd = float("inf")  # no re-prepare in tests
    return e


class HandBackTest(unittest.TestCase):
    def test_activity_leaves_the_fill_level(self):
        e = engine_with("activity")
        e.used = 0.5
        e._hand_back_light()
        (kind, mode, colors), = e.box.calls
        self.assertEqual((kind, mode), ("hw", mdr1.MODE_STATIC))
        lit = [c != (0, 0, 0) for c in colors[1:]]
        self.assertEqual(lit, [False] * 3 + [True] * 3)   # half full, growing from the last LED

    def test_animated_effect_keeps_its_last_frame(self):
        e = engine_with("kitt")
        e.last_colors = [(10 * i, 0, 0) for i in range(effects.N)]
        e._hand_back_light()
        (_, _, colors), = e.box.calls
        self.assertEqual(colors[1:], e.last_colors)

    def test_animated_effect_leaves_static_colors(self):
        e = engine_with("kitt", exit_light="static")
        e.direct = True
        e._hand_back_light()
        (kind, mode, colors), = e.box.calls
        self.assertEqual((kind, mode), ("hw", mdr1.MODE_STATIC))
        expected = effects.EFFECTS["static"].colors(e.settings["effects"]["static"])
        self.assertEqual(colors[1:], expected)
        self.assertEqual(colors[0], (0, 0, 0))   # the dead first LED stays off

    def test_animated_effect_can_turn_the_light_off(self):
        e = engine_with("activity", exit_light="off")
        e._hand_back_light()
        (_, _, colors), = e.box.calls
        self.assertEqual(set(colors), {(0, 0, 0)})

    def test_hardware_effect_already_running_is_left_alone(self):
        e = engine_with("breathing")
        p = e.settings["effects"]["breathing"]
        e.hw_sig = ("breathing", tuple(sorted(p.items())))
        e._hand_back_light()
        self.assertEqual(e.box.calls, [])


if __name__ == "__main__":
    unittest.main()
