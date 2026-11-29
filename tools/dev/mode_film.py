"""Show every effect number of the box in turn, with the number in big type at the bottom of the screen, to film
the box and the number together (admin; close MDR1 RGB first).

    python tools/dev/mode_film.py [--first 1 --last 31 --seconds 6 --color 00ff00]

Each number is shown for --seconds, then the light goes off for one second. Times are logged to mode_film.log
in %TEMP%.
"""
import argparse
import ctypes
import logging
import os
import sys
import time
import tkinter as tk
from ctypes import wintypes

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

from mdr1rgb.device import mdr1  # noqa: E402

BG, FG, MUTED, ACCENT = "#0b0c10", "#ffffff", "#9aa3b5", "#5b8cff"


def work_area():
    rect = wintypes.RECT()
    ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(rect), 0)  # SPI_GETWORKAREA
    return rect.left, rect.top, rect.right, rect.bottom


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--first", type=int, default=1)
    ap.add_argument("--last", type=int, default=31)
    ap.add_argument("--seconds", type=float, default=6.0)
    ap.add_argument("--color", default="00ff00")
    a = ap.parse_args()
    color = tuple(int(a.color[i:i + 2], 16) for i in (0, 2, 4))
    logging.basicConfig(filename=os.path.join(os.environ.get("TEMP", "."), "mode_film.log"), level=logging.INFO,
                        format="%(asctime)s %(message)s")
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass

    box = mdr1.MDR1.open()
    box.prepare()
    off = [(0, 0, 0)] * mdr1.LED_COUNT
    box.hw_effect(mdr1.MODE_STATIC, off)

    root = tk.Tk()
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    root.configure(bg=BG)
    left, top, right, bottom = work_area()
    height = (bottom - top) * 2 // 5
    root.geometry("%dx%d+%d+%d" % (right - left, height, left, bottom - height))
    big = tk.Label(root, bg=BG, fg=FG, font=("Segoe UI", 110, "bold"))
    big.pack(expand=True)
    small = tk.Label(root, bg=BG, fg=MUTED, font=("Segoe UI", 22))
    small.pack(pady=(0, 20))
    start = tk.Label(root, text="Empezar", bg=ACCENT, fg=FG, font=("Segoe UI", 24, "bold"), padx=40, pady=12,
                     cursor="hand2")
    big.configure(text="Listo para grabar")
    small.configure(text="Empezá a grabar y tocá «Empezar». Son %d números de %g s cada uno (unos %d minutos)."
                    % (a.last - a.first + 1, a.seconds, round((a.last - a.first + 1) * (a.seconds + 1) / 60)))
    start.pack(pady=(0, 30))
    state = {"m": a.first - 1, "t0": None}

    def send(mode, colors):
        try:
            box.prepare()
            box.hw_effect(mode, colors)
        except OSError as e:
            logging.error("modo %d: %s", mode, e)

    def next_number():
        state["m"] += 1
        m = state["m"]
        if m > a.last:
            send(mdr1.MODE_STATIC, off)
            big.configure(text="Terminado")
            small.configure(text="Ya podés cortar el video. Esta ventana se cierra sola en 5 segundos.")
            logging.info("fin")
            root.after(5000, close)
            return
        big.configure(text="Número %d" % m)
        small.configure(text="mirá la caja")
        send(m, [color] * mdr1.LED_COUNT)
        logging.info("numero %d (%.1f s desde el inicio)", m, time.monotonic() - state["t0"])
        root.after(int(a.seconds * 1000), pause)

    def pause():
        big.configure(text="·")
        small.configure(text="apagado")
        send(mdr1.MODE_STATIC, off)
        root.after(1000, next_number)

    def begin(_event=None):
        start.pack_forget()
        state["t0"] = time.monotonic()
        logging.info("inicio")
        big.configure(text="Arranca en 3…")
        small.configure(text="")
        root.after(3000, next_number)

    def close(_event=None):
        try:
            send(mdr1.MODE_STATIC, off)
            box.close()
        finally:
            root.destroy()

    start.bind("<Button-1>", begin)
    root.bind("<Escape>", close)
    root.mainloop()


if __name__ == "__main__":
    main()
