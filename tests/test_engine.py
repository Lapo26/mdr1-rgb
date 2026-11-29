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

    def save(self):
        self.calls.append(("save",))


def engine_with(mode, **general):
    s = config.defaults()
    s.update(mode=mode, **general)
    e = Engine(s, threading.Lock())
    e.box = FakeBox()
    e.last_cmd = float("inf")  # no re-prepare in tests
    return e


def hw_calls(box):
    return [c for c in box.calls if c[0] == "hw"]


class HandBackTest(unittest.TestCase):
    def test_activity_leaves_the_fill_level(self):
        e = engine_with("activity")
        e.used = 0.5
        e._hand_back_light()
        (kind, mode, colors), = hw_calls(e.box)
        self.assertEqual(mode, mdr1.MODE_STATIC)
        lit = [c != (0, 0, 0) for c in colors[1:]]
        self.assertEqual(lit, [False] * 3 + [True] * 3)   # half full, growing from the last LED

    def test_kitt_uses_the_box_sweep(self):
        e = engine_with("kitt")
        e._hand_back_light()
        (_, mode, colors), = hw_calls(e.box)
        self.assertEqual(mode, 7)
        self.assertEqual(set(colors), {(255, 0, 0)})   # one color in every slot, the dead one too

    def test_animated_effect_keeps_its_last_frame(self):
        e = engine_with("fire")
        e.last_colors = [(10 * i, 0, 0) for i in range(effects.N)]
        e._hand_back_light()
        (_, _, colors), = hw_calls(e.box)
        self.assertEqual(colors[1:], e.last_colors)

    def test_animated_effect_leaves_static_colors(self):
        e = engine_with("kitt", exit_light="static")
        e.direct = True
        e._hand_back_light()
        (kind, mode, colors), = hw_calls(e.box)
        self.assertEqual(mode, mdr1.MODE_STATIC)
        expected = effects.EFFECTS["static"].colors(e.settings["effects"]["static"])
        self.assertEqual(colors[1:], expected)
        self.assertEqual(colors[0], colors[1])   # the dead slot copies the first color

    def test_animated_effect_can_turn_the_light_off(self):
        e = engine_with("activity", exit_light="off")
        e._hand_back_light()
        (_, _, colors), = hw_calls(e.box)
        self.assertEqual(set(colors), {(0, 0, 0)})


class SaveTest(unittest.TestCase):
    def test_exit_light_is_saved_once(self):
        e = engine_with("activity")
        e.used = 0.5
        e._hand_back_light()
        e._hand_back_light()
        self.assertEqual(e.box.calls[-1], ("save",))
        self.assertEqual(e.box.calls.count(("save",)), 1)   # same look: memory is not written again

    def test_saving_can_be_turned_off(self):
        e = engine_with("kitt", save_light=False)
        e._hand_back_light()
        self.assertNotIn(("save",), e.box.calls)
        self.assertEqual(len(hw_calls(e.box)), 1)

    def test_hardware_effect_already_running_and_saved_is_left_alone(self):
        e = engine_with("breathing")
        look = e._exit_look(e.settings)
        e.hw_look = e.saved_look = look
        e._hand_back_light()
        self.assertEqual(e.box.calls, [])

    def test_save_command_bytes(self):
        t = mdr1.RecordingTransport()
        mdr1.MDR1(t).save()
        self.assertEqual([data.hex(" ") for _, data, _ in t.sent], ["00 80 a0", "01 aa"])


if __name__ == "__main__":
    unittest.main()
