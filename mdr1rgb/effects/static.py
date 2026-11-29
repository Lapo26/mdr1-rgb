from .base import BRIGHTNESS, N, HardwareEffect, hex_rgb

LED_DEFAULTS = ["#ff0000", "#ff8000", "#ffff00", "#00ff00", "#00c8ff", "#a000ff"]


class Static(HardwareEffect):
    key, name, description = "static", "Estático", "Un color fijo o uno por LED"
    category, order = "Básicos", 10
    params = dict({"color": "#ff0000", "per_led": False},
                  **{"led%d" % (i + 1): c for i, c in enumerate(LED_DEFAULTS[:N])})
    TOGGLE = ("toggle", "per_led", "Un color por LED", "Elegí el color de cada LED por separado", True)
    ONE = ("color", "color", "Color")
    EACH = ("leds", "led", "Colores por LED")

    def controls_for(self, p):
        return [self.TOGGLE, self.EACH if p["per_led"] else self.ONE, BRIGHTNESS]

    def all_controls(self):
        return [self.TOGGLE, self.ONE, self.EACH, BRIGHTNESS]

    def colors(self, p):
        if p["per_led"]:
            return [hex_rgb(p["led%d" % (i + 1)]) for i in range(N)]
        return [hex_rgb(p["color"])] * N

    def hw(self, p):
        return 1, self.colors(p), 2

    def preview(self, t, p, used):
        return self.colors(p)
