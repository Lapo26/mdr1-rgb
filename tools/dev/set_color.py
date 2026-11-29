"""Set fixed colors on the box from the command line (admin console). Close MDR1 RGB first.

    python tools/dev/set_color.py ff0000                 all LEDs red
    python tools/dev/set_color.py ff0000 00ff00 ...      one color per visible LED (up to 6)
    python tools/dev/set_color.py ff0000 --dry-run       only print the commands
    python tools/dev/set_color.py --walk                 light the LEDs one by one (to identify them)
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

from mdr1rgb.device import mdr1  # noqa: E402


def parse(text):
    c = text.lstrip("#")
    if len(c) != 6:
        raise argparse.ArgumentTypeError("usá 6 dígitos hex, por ejemplo ff0000")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def slots(colors):
    frame = [(0, 0, 0)] * mdr1.LED_COUNT
    for slot, c in zip(mdr1.WORKING_SLOTS, colors):
        frame[slot] = c
    return frame


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("colors", nargs="*", type=parse)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--walk", action="store_true")
    a = ap.parse_args()
    n = len(mdr1.WORKING_SLOTS)
    if a.dry_run:
        t = mdr1.RecordingTransport()
        box = mdr1.MDR1(t)
    else:
        box = mdr1.MDR1.open()
    try:
        box.prepare()
        if a.walk:
            for i in range(n):
                box.hw_effect(mdr1.MODE_STATIC, slots([(0, 0, 0)] * i + [(255, 255, 255)]))
                print("LED %d" % (i + 1), flush=True)
                time.sleep(2)
        elif a.colors:
            colors = a.colors * n if len(a.colors) == 1 else a.colors[:n]
            box.hw_effect(mdr1.MODE_STATIC, slots(colors))
        else:
            ap.error("indicá colores o --walk")
        if a.dry_run:
            for cdb, data, in_len in t.sent:
                print(cdb.hex(" "), data.hex(" ") if data else "(lee %d bytes)" % in_len)
    finally:
        box.close()


if __name__ == "__main__":
    main()
