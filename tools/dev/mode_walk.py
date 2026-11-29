"""Walk through the controller's own effects and record which ones work (admin; close MDR1 RGB first).

    python tools/dev/mode_walk.py RESULTS.json              which number is which effect
    python tools/dev/mode_walk.py RESULTS.json --colors     which effects use the colors we send (all green)
    python tools/dev/mode_walk.py RESULTS.json --hidden     numbers 15..31: look for undocumented effects

The box has effects of its own, identified by a number. The names below are the usual ones for this controller
chip (ENE) on other devices; the walk confirms what this box really shows. Results are saved after each answer.
"""
import argparse
import json
import logging
import os
import sys
import traceback
import tkinter as tk

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

from mdr1rgb.device import mdr1  # noqa: E402

# number -> (probable name, what it usually looks like)
MODES = [
    ("Apagado", "Todos los LEDs apagados."),
    ("Estático", "Cada LED fijo en su color: rojo, naranja, amarillo, verde, azul y violeta."),
    ("Respiración", "Los colores se encienden y apagan suavemente."),
    ("Destello", "Los colores parpadean (prende y apaga de golpe)."),
    ("Ciclo de colores", "Todos los LEDs juntos pasan por todos los colores, uno tras otro."),
    ("Arcoíris", "Un arcoíris que se desplaza a lo largo de la barra."),
    ("Ciclo con respiración", "Pasa por todos los colores mientras se enciende y apaga suave."),
    ("Persecución con desvanecido", "Una luz recorre la barra dejando una estela que se apaga."),
    ("Persecución de colores con desvanecido", "Como la anterior, pero cambiando de color."),
    ("Persecución", "Una luz o grupo de luces corre de un lado al otro."),
    ("Persecución de colores", "Luces que corren y cambian de color."),
    ("Onda de colores", "Una onda de colores que avanza por la barra."),
    ("Arcoíris pulsante", "Arcoíris que late o se mueve a pulsos."),
    ("Parpadeo al azar", "LEDs que titilan al azar."),
    ("Música", "Reacciona al sonido (puede quedar quieto o apagado)."),
]
COLORS = [(0, 0, 0), (255, 0, 0), (255, 140, 0), (255, 255, 0), (0, 255, 0), (0, 120, 255), (180, 0, 255)]
BG, CARD, FG, MUTED, ACCENT, OK, BAD = "#14161c", "#1f232c", "#e9ecf2", "#8a92a3", "#5b8cff", "#3ddc84", "#ff5470"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("results")
    ap.add_argument("--colors", action="store_true", help="send every LED green and ask if the effect uses it")
    ap.add_argument("--hidden", action="store_true", help="try the numbers after the known effects")
    a = ap.parse_args()
    logging.basicConfig(filename=os.path.splitext(a.results)[0] + ".log", level=logging.INFO,
                        format="%(asctime)s %(message)s")
    results = {}
    if os.path.exists(a.results):
        with open(a.results, encoding="utf-8") as f:
            results = json.load(f)

    box = mdr1.MDR1.open()
    box.prepare()
    logging.info("caja abierta: %s", box.path)
    if a.hidden:
        order = list(range(len(MODES), 32))
    elif a.colors:
        order = [3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13]
    else:
        order = list(range(len(MODES)))
    colors = [(0, 255, 0)] * mdr1.LED_COUNT if (a.colors or a.hidden) else COLORS
    info = lambda m: MODES[m] if m < len(MODES) else (  # noqa: E731
        "Número %d (escondido)" % m, "No sabemos si hace algo: es lo que estamos averiguando.")
    state = {"i": 0, "speed": 2}

    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass
    root = tk.Tk()
    root.title("Efectos propios de la caja")
    root.configure(bg=BG, padx=26, pady=20)
    root.attributes("-topmost", True)
    font = lambda size, bold=False: ("Segoe UI", size, "bold" if bold else "normal")  # noqa: E731

    steps = ("Cómo usar esta ventana:\n"
             "1. Mirá la luz de la caja. Le mandamos TODOS los LEDs en VERDE.\n"
             "2. Fijate si el efecto se ve verde o usa sus propios colores, y tocá un botón.\n"
             "3. Pasa sola al siguiente. Son %d. Al terminar, cerrá la ventana." % len(order)) if a.colors else (
             "Cómo usar esta ventana:\n"
             "1. Mirá la luz de la caja. Le mandamos TODOS los LEDs en VERDE.\n"
             "2. Si hace algo (cualquier cosa: se mueve, parpadea, cambia de color...), tocá «Hace algo» y contá qué.\n"
             "   Si se apaga o no cambia nada, tocá «No hace nada». Esperá unos segundos antes de responder.\n"
             "3. Pasa sola al siguiente. Son %d. Al terminar, cerrá la ventana." % len(order)) if a.hidden else (
             "Cómo usar esta ventana:\n"
             "1. Mirá la luz de la caja.\n"
             "2. Compará con la descripción de abajo y tocá uno de los tres botones.\n"
             "3. Pasa sola al siguiente efecto. Son 15. Al terminar, cerrá la ventana.")
    tk.Label(root, text=steps, bg=BG, fg=MUTED, font=font(10), justify="left").pack(anchor="w", pady=(0, 14))

    card = tk.Frame(root, bg=CARD, padx=20, pady=16)
    card.pack(fill="x")
    counter = tk.Label(card, bg=CARD, fg=MUTED, font=font(10))
    counter.pack(anchor="w")
    name = tk.Label(card, bg=CARD, fg=FG, font=font(24, True))
    name.pack(anchor="w")
    desc = tk.Label(card, bg=CARD, fg=FG, font=font(12), wraplength=620, justify="left")
    desc.pack(anchor="w", pady=(4, 0))
    answer = tk.Label(card, bg=CARD, font=font(10, True))
    answer.pack(anchor="w", pady=(8, 0))

    buttons = tk.Frame(root, bg=BG)
    buttons.pack(fill="x", pady=(14, 6))
    other = tk.Frame(root, bg=BG)
    tk.Label(other, text="¿Qué ves entonces? (Enter para guardar)", bg=BG, fg=FG, font=font(10)).pack(anchor="w")
    entry = tk.Entry(other, font=font(12), bg=CARD, fg=FG, insertbackground=FG, relief="flat")
    entry.pack(fill="x", ipady=6, pady=(4, 0))

    nav = tk.Frame(root, bg=BG)
    status = tk.Label(root, bg=BG, fg=MUTED, font=font(9))

    def save():
        with open(a.results, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=1)

    def show():
        m = order[state["i"]]
        counter.configure(text="Efecto %d de %d  ·  número interno %d" % (state["i"] + 1, len(order), m))
        name.configure(text=info(m)[0])
        if a.hidden:
            desc.configure(text=info(m)[1])
        elif a.colors:
            wait = " Esperá unos 10 segundos: la otra vez no mostró nada." if m in (7, 9) else ""
            desc.configure(text="Normalmente: " + MODES[m][1] + "\n¿Se ve verde?" + wait)
        else:
            desc.configure(text="Debería verse así: " + MODES[m][1])
        r = results.get(str(m))
        if r:
            text = {"si": "✓ Respondiste: se ve así", "nada": "Respondiste: no hace nada",
                    "verde": "✓ Respondiste: se ve verde", "otros": "Respondiste: usa otros colores"}.get(
                r["result"], "Respondiste: otra cosa — " + r.get("note", ""))
            answer.configure(text=text, fg=OK if r["result"] in ("si", "verde") else MUTED)
        else:
            answer.configure(text="")
        other.pack_forget()
        try:
            box.prepare()
            box.hw_effect(m, colors, state["speed"])
            logging.info("modo %d velocidad %d enviado", m, state["speed"])
            status.configure(text="Velocidad %d (0 = la más rápida, 4 = la más lenta)" % state["speed"], fg=MUTED)
        except Exception as e:  # noqa: BLE001 - show any failure in the window and the log
            logging.error("modo %d: %s", m, traceback.format_exc())
            status.configure(text="La caja no aceptó este efecto: %s" % e, fg=BAD)

    def record(result, note=""):
        m = order[state["i"]]
        results[str(m)] = {"name": info(m)[0], "result": result, "note": note, "speed": state["speed"]}
        save()
        go(1)

    def ask_other():
        other.pack(fill="x", pady=(4, 8), before=nav)
        entry.delete(0, "end")
        entry.focus_set()

    def go(delta):
        if 0 <= state["i"] + delta < len(order):
            state["i"] += delta
            show()
        elif delta > 0:
            status.configure(text="¡Listo, terminaste! Ya podés cerrar la ventana.", fg=OK)

    def speed(delta):
        state["speed"] = max(0, min(4, state["speed"] + delta))
        show()

    style = dict(fg=FG, activeforeground=FG, relief="flat", font=font(11), padx=14, pady=8, cursor="hand2")
    if a.hidden:
        tk.Button(buttons, text="Hace algo", command=ask_other,
                  **dict(style, bg="#1f6f45", activebackground=OK)).pack(side="left")
    elif a.colors:
        tk.Button(buttons, text="✓ Se ve verde", command=lambda: record("verde"),
                  **dict(style, bg="#1f6f45", activebackground=OK)).pack(side="left")
        tk.Button(buttons, text="Usa otros colores", command=lambda: record("otros"),
                  **dict(style, bg="#262b36", activebackground=ACCENT)).pack(side="left", padx=8)
    else:
        tk.Button(buttons, text="✓ Se ve así", command=lambda: record("si"),
                  **dict(style, bg="#1f6f45", activebackground=OK)).pack(side="left")
        tk.Button(buttons, text="Se ve otra cosa", command=ask_other,
                  **dict(style, bg="#262b36", activebackground=ACCENT)).pack(side="left", padx=8)
    tk.Button(buttons, text="No hace nada / apagada", command=lambda: record("nada"),
              **dict(style, bg="#262b36", activebackground=ACCENT)).pack(side="left")
    entry.bind("<Return>", lambda e: record("otro", entry.get().strip()))

    nav.pack(fill="x", pady=(8, 0))
    small = dict(style, bg="#262b36", activebackground=ACCENT, font=font(9), padx=10, pady=4)
    tk.Button(nav, text="◀ Volver al anterior", command=lambda: go(-1), **small).pack(side="left")
    tk.Button(nav, text="Saltear ▶", command=lambda: go(1), **small).pack(side="left", padx=6)
    tk.Button(nav, text="Más lento", command=lambda: speed(1), **small).pack(side="right")
    tk.Button(nav, text="Más rápido", command=lambda: speed(-1), **small).pack(side="right", padx=6)
    status.pack(anchor="w", pady=(10, 0))

    def close():
        box.close()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", close)
    show()
    root.mainloop()


if __name__ == "__main__":
    main()
