"""The commands built for the box must match, byte for byte, what the official software sends."""
import unittest

from mdr1rgb.device import mdr1


def ene(hexstr):
    return bytes.fromhex(hexstr.replace(" ", ""))


class ProtocolTest(unittest.TestCase):
    def setUp(self):
        self.t = mdr1.RecordingTransport()
        self.box = mdr1.MDR1(self.t)

    def payloads(self):
        return [data for cdb, data, _ in self.t.sent if cdb[0] == 0xE3 and cdb[4] == 0x3D]

    def test_effect_matches_capture(self):
        # Startup sequence captured from HIKSEMI RGB Software 1.0.0.4 (mode 7, 7 different colors)
        colors = [(0x82, 0x00, 0x02), (255, 255, 0), (0, 255, 0), (0, 255, 255), (0, 0, 255), (255, 0, 255),
                  (255, 255, 255)]
        self.box.hw_effect(7, colors, speed=2)
        expected = ["00 81 60", "03 08 82 02 00 ff 00 ff 00 00", "00 81 68", "03 08 ff 00 ff ff 00 ff 00 ff",
                    "00 81 70", "03 05 ff 00 ff ff ff", "00 80 20", "03 04 00 07 02 00", "00 80 2f", "01 01"]
        self.assertEqual(self.payloads(), [ene(x) for x in expected])

    def test_ene_writes_use_the_captured_cdb(self):
        self.box.direct_on()
        for cdb, data, in_len in self.t.sent:
            self.assertEqual(in_len, 0)
            self.assertEqual(cdb, ene("e3 000000 3d 000000 67 000000") + bytes([len(data)]) + bytes(3))

    def test_prepare_matches_capture(self):
        self.box.prepare()
        cdbs = [cdb[:13].hex(" ") for cdb, _, _ in self.t.sent]
        self.assertEqual(cdbs, [
            "e2 00 00 00 a6 00 00 00 00 00 00 00 01", "e2 00 00 00 b5 00 00 00 00 00 00 00 74",
            "e2 00 00 00 a2 00 00 00 c8 00 50 b3 04", "e2 00 00 00 a2 00 00 00 5c 00 50 b3 04",
            "e2 00 00 00 92 00 00 00 c4 00 50 b3 04", "e2 00 00 00 92 00 00 00 00 40 00 ac 60",
            "e3 00 00 00 41 09 04 00 00 00 00 00 01", "e3 00 00 00 41 0a 04 00 00 00 00 00 01",
            "e3 00 00 00 3f 00 00 00 67 00 00 00 01"])
        self.assertEqual([d for _, d, _ in self.t.sent[6:]], [b"\x0d"] * 3)

    def test_only_known_command_shapes(self):
        self.box.prepare()
        self.box.hw_effect(1, [(1, 2, 3)] * 7)
        self.box.direct_on()
        self.box.frame([(9, 8, 7)] * 7)
        for cdb, data, in_len in self.t.sent:
            self.assertIn(cdb[0], (0xE2, 0xE3))
            if cdb[0] == 0xE3:
                self.assertIn(cdb[4], (0x3D, 0x3F, 0x41))
                self.assertLessEqual(len(data), 10)

    def test_speed_is_clamped(self):
        self.box.hw_effect(2, [(0, 0, 0)] * 7, speed=99)
        self.assertIn(ene("03 04 00 02 04 00"), self.payloads())


if __name__ == "__main__":
    unittest.main()
