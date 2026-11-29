"""Color al azar. One of the box's own effects: it keeps running, and can be saved in the box, without the app."""
import random

from .base import HardwareEffect, N, RAINBOW6, SPEED, box_speed, hsv


class BoxFlicker(HardwareEffect):
    key, name, description = "box_flicker", "Color al azar", "Un color fijo que cambia al azar cada tanto"
    category, order = "De la caja", 90
    params = {"speed": 5}
    controls = [SPEED]
    MODE = 13

    def hw(self, p):
        return self.MODE, list(RAINBOW6), box_speed(p)  # the box uses its own colors here

    def preview(self, t, p, used):  # based on a video of the box at the default speed
        k = int(t / 6)                               # the video showed one color for its whole 6 s
        return [hsv(random.Random(k).random())] * N
