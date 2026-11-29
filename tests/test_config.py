"""The settings file is untrusted input: anything invalid must fall back to the defaults."""
import unittest

from mdr1rgb import config


class ConfigTest(unittest.TestCase):
    def test_rejects_invalid_values(self):
        s = config.sanitize({
            "mode": "rm -rf", "theme": 3, "autostart": "yes", "alert_pct": 150, "alert_color": "red",
            "threshold_kb": True,
            "effects": {"kitt": {"color": "#12345", "speed": 11, "brightness": 2, "extra": "x"},
                        "static": {"per_led": 1, "led1": "#ABCDEF"},
                        "canister": {"source": "network"},
                        "unknown": {"a": 1}},
        })
        d = config.defaults()
        for key in ("mode", "theme", "autostart", "alert_pct", "alert_color", "threshold_kb"):
            self.assertEqual(s[key], d[key], key)
        self.assertEqual(s["effects"]["kitt"], d["effects"]["kitt"])
        self.assertEqual(s["effects"]["static"]["led1"], "#ABCDEF")
        self.assertIs(s["effects"]["static"]["per_led"], False)
        self.assertEqual(s["effects"]["canister"]["source"], "auto")
        self.assertNotIn("unknown", s["effects"])

    def test_accepts_valid_values(self):
        s = config.sanitize({"mode": "fire", "theme": "light", "alert_enabled": True, "alert_pct": 95,
                             "effects": {"fire": {"speed": 9, "brightness": 40}}})
        self.assertEqual((s["mode"], s["theme"], s["alert_enabled"], s["alert_pct"]), ("fire", "light", True, 95))
        self.assertEqual((s["effects"]["fire"]["speed"], s["effects"]["fire"]["brightness"]), (9, 40))

    def test_not_a_dict(self):
        self.assertEqual(config.sanitize(["nope"]), config.defaults())


if __name__ == "__main__":
    unittest.main()
