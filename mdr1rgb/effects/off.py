from .base import N, HardwareEffect


class Off(HardwareEffect):
    key, name, description = "off", "Apagado", "Luz apagada"
    category, order = "Básicos", 0

    def hw(self, p):
        return 1, (0, 0, 0), 2

    def preview(self, t, p, used):
        return [(0, 0, 0)] * N
