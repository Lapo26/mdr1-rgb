"""Every effect must produce N valid colors in any situation and declare consistent controls."""
import unittest

from mdr1rgb import config, effects
from mdr1rgb.device import mdr1
from mdr1rgb.effects import N, Context


def valid(colors):
    return len(colors) == N and all(len(c) == 3 and all(isinstance(v, int) and 0 <= v <= 255 for v in c)
                                    for c in colors)


class EffectsTest(unittest.TestCase):
    def test_registry(self):
        self.assertIn("activity", effects.EFFECTS)
        self.assertEqual(len(effects.EFFECTS), len(effects.EFFECT_MODULES))
        for eff in effects.EFFECTS.values():
            self.assertIn(eff.category, effects.CATEGORIES)
            self.assertIn("brightness", eff.params)

    def test_preview_and_render(self):
        for key, eff in effects.EFFECTS.items():
            p = dict(eff.params)
            for t in (0.0, 0.5, 2.9, 3.1, 6.2, 8.9, 123.4):
                self.assertTrue(valid(eff.preview(t, p, 0.73)), key)
            if eff.kind == "anim":
                ctx = Context()
                for i, (r, w, audio, mic) in enumerate([(0, 0, 0, 0), (5e8, 0, 1, 1), (0, 5e8, 0.5, 0.9),
                                                        (5e8, 5e8, 0.2, 0.1), (0, 0, 0, 0)] * 20):
                    ctx.now, ctx.dt = i / 30, 1 / 30
                    ctx.read_rate, ctx.write_rate, ctx.audio, ctx.mic, ctx.used = r, w, audio, mic, 0.5
                    colors, period = eff.render(ctx, p)
                    self.assertTrue(valid(colors), key)
                    self.assertTrue(0 < period <= 1, key)
            else:
                mode, colors, speed = eff.hw(p)
                self.assertIn(mode, mdr1.KNOWN_MODES, key)
                self.assertTrue(0 <= speed <= 4)

    def test_box_versions_use_known_modes(self):
        for key, eff in effects.EFFECTS.items():
            if eff.kind == "anim" and eff.box_version(eff.params) is not None:
                mode, colors, speed = eff.box_version(eff.params)
                self.assertIn(mode, mdr1.KNOWN_MODES, key)
                self.assertEqual(len(colors), N, key)
                self.assertTrue(0 <= speed <= 4, key)

    def test_controls_refer_to_params(self):
        for key, eff in effects.EFFECTS.items():
            for c in eff.all_controls():
                kind, name = c[0], c[1]
                if kind == "gradient":
                    self.assertIn(name + "2", eff.params, key)
                if kind == "leds":
                    for i in range(N):
                        self.assertIn("%s%d" % (name, i + 1), eff.params, key)
                else:
                    self.assertIn(name, eff.params, key)

    def test_defaults_survive_validation(self):
        self.assertEqual(config.sanitize(config.defaults()), config.defaults())

    def test_canister_microphone_is_a_decibel_meter(self):
        eff = effects.EFFECTS["canister"]
        p = dict(eff.params, source="mic")
        floor = 0.2
        full = eff.input_marker(p, "mic", {"mic_floor": floor})
        ctx = effects.Context()
        ctx.mic_floor = floor

        def settle(mic):
            for i in range(60):
                ctx.now, ctx.dt, ctx.mic = ctx.now + 1 / 30, 1 / 30, mic
                eff.render(ctx, p)
            return ctx.state["level"]

        self.assertEqual(settle(floor), 0.0)                       # room noise: empty
        self.assertEqual(settle(floor + (full - floor) * 0.3), 0.0)       # talking: nothing
        self.assertAlmostEqual(settle(floor + (full - floor) * 0.7), 0.5, delta=0.05)   # louder: half full
        self.assertLess(settle(floor), 0.02)                      # quiet again: drains

    def test_canister_microphone_fills_and_flashes(self):
        eff = effects.EFFECTS["canister"]
        p = dict(eff.params, source="mic")
        self.assertEqual(eff.needs(p), {"mic"})
        ctx = Context()
        flashed = False
        for i in range(400):  # loud screaming
            ctx.now, ctx.dt, ctx.mic = i / 30, 1 / 30, 1.0
            eff.render(ctx, p)
            flashed = flashed or ctx.now < ctx.state.get("flash_until", 0)
        self.assertTrue(flashed)


if __name__ == "__main__":
    unittest.main()
