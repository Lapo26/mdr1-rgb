"""Flat, themeable widgets drawn on Tk canvases with antialiased shapes (see aa.py).

Every widget takes the theme dict `t` and sizes in logical pixels; px() converts to the display scale.
"""
import tkinter as tk
from tkinter import colorchooser

from . import aa
from .theme import blend, font, px, rgb, to_hex

PRESETS = ["#ff0000", "#ff3000", "#ff7a00", "#ffc400", "#ffff00", "#9dff00", "#00ff00", "#00ff9c",
           "#00ffff", "#0080ff", "#0000ff", "#6a00ff", "#b000ff", "#ff00ff", "#ff0080", "#ffffff"]


class _Canvas(tk.Canvas):
    def __init__(self, parent, t, width, height, bg_key="card", **kw):
        super().__init__(parent, width=width, height=height, highlightthickness=0, bd=0, bg=t[bg_key], **kw)
        self.t = t
        self.bg_color = t[bg_key]
        self._cache = {}

    def set_item(self, item, **kw):
        """itemconfigure only when something changed (keeps animations cheap)."""
        key = tuple(sorted(kw.items()))
        if self._cache.get(item) != key:
            self._cache[item] = key
            self.itemconfigure(item, **kw)

    def hand_cursor(self, *items):
        for item in items:
            self.tag_bind(item, "<Enter>", lambda e: self.configure(cursor="hand2"))
            self.tag_bind(item, "<Leave>", lambda e: self.configure(cursor=""))


def label(parent, t, text, size=10, color="text", bold=False, bg="card", display=False, **kw):
    return tk.Label(parent, text=text, bg=t[bg], fg=t[color], font=font(size, bold, display), **kw)


class Divider(tk.Frame):
    def __init__(self, parent, t):
        super().__init__(parent, bg=t["border"], height=1)


class Card(tk.Frame):
    """Rounded card. Put children in `.body`."""

    def __init__(self, parent, t, title=None, pad=16, radius=14):
        super().__init__(parent, bg=t["bg"])
        self.t, self.pad, self.radius = t, px(pad), px(radius)
        self.cv = tk.Canvas(self, bg=t["bg"], highlightthickness=0, bd=0)
        self.cv.pack(fill="both", expand=True)
        self.body = tk.Frame(self.cv, bg=t["card"])
        if title:
            label(self.body, t, title, size=9, color="muted", bold=True).pack(anchor="w", pady=(0, px(6)))
        self._win = self.cv.create_window(self.pad, self.pad, window=self.body, anchor="nw")
        self._size = None
        self.body.bind("<Configure>", self._fit)
        self.cv.bind("<Configure>", self._redraw)

    def _fit(self, _e=None):
        self.cv.configure(width=self.body.winfo_reqwidth() + 2 * self.pad,
                          height=self.body.winfo_reqheight() + 2 * self.pad)

    def _redraw(self, _e=None):
        w, h = self.cv.winfo_width(), self.cv.winfo_height()
        if w < 4 or h < 4 or (w, h) == self._size:
            return
        self._size = (w, h)
        self.cv.delete("bg")
        aa.round_rect(self.cv, 0, 0, w, h, self.radius, self.t["card"], self.t["bg"], outline=self.t["border"],
                      tags=("bg",))
        self.cv.tag_lower("bg")
        self.cv.itemconfigure(self._win, width=max(1, w - 2 * self.pad))


class Toggle(_Canvas):
    """Label (+ optional description) on the left, switch on the right."""

    def __init__(self, parent, t, text, value, on_change, sub=None, width=360):
        h = px(48 if sub else 34)
        super().__init__(parent, t, px(width), h, cursor="hand2")
        self.value, self.on_change = bool(value), on_change
        self.create_text(0, px(15 if sub else 17), text=text, anchor="w", fill=t["text"], font=font(10))
        if sub:
            self.create_text(0, px(34), text=sub, anchor="w", fill=t["muted"], font=font(8))
        sw, sh = px(44), px(24)
        x2 = px(width) - px(2)
        self.cy = h // 2
        self.track_imgs = {v: aa.pill(sw, sh, t["accent"] if v else t["track"], t["card"]) for v in (True, False)}
        d = sh - px(6)
        self.knob_imgs = {v: aa.circle(d, t["knob"], t["accent"] if v else t["track"]) for v in (True, False)}
        self.track = aa.image_item(self, x2 - sw, self.cy, self.track_imgs[self.value], anchor="w")
        self.kx_off, self.kx_on = x2 - sw + sh // 2, x2 - sh // 2
        self.knob = aa.image_item(self, self.kx_on if self.value else self.kx_off, self.cy, self.knob_imgs[self.value])
        self.bind("<Button-1>", self._click)

    def _click(self, _e):
        self.value = not self.value
        self.itemconfigure(self.track, image=self.track_imgs[self.value])
        self.itemconfigure(self.knob, image=self.knob_imgs[self.value])
        start, end = (self.kx_off, self.kx_on) if self.value else (self.kx_on, self.kx_off)
        for i in range(1, 7):  # short slide
            self.after(i * 14, lambda f=i / 6: self.winfo_exists() and self.coords(self.knob, start + (end - start) * f,
                                                                                    self.cy))
        self.on_change(self.value)


class Slider(_Canvas):
    """Label + value on top; rounded track with accent fill and a round knob (never clipped)."""

    def __init__(self, parent, t, text, lo, hi, value, on_change, fmt="{}", width=360):
        h = px(52)
        super().__init__(parent, t, px(width), h, cursor="hand2")
        self.lo, self.hi, self.value, self.on_change, self.fmt = lo, hi, value, on_change, fmt
        w = px(width)
        self.create_text(0, px(12), text=text, anchor="w", fill=t["text"], font=font(10))
        self.val_txt = self.create_text(w, px(12), anchor="e", fill=t["muted"], font=font(10))
        self.ty = px(36)
        self.th = px(6)
        self.kd = px(20)                       # knob diameter
        margin = self.kd // 2 + px(3)          # room for the knob and its ring at both ends
        self.x1, self.x2 = margin, w - margin
        cap = lambda color: aa.circle(self.th, color, t["card"])  # noqa: E731
        aa.image_item(self, self.x1, self.ty, cap(t["track"]))
        aa.image_item(self, self.x2, self.ty, cap(t["track"]))
        self.create_rectangle(self.x1, self.ty - self.th // 2, self.x2, self.ty - self.th // 2 + self.th,
                              fill=t["track"], outline="")
        self.fill_cap = aa.image_item(self, self.x1, self.ty, cap(t["accent"]))
        self.fill = self.create_rectangle(0, 0, 0, 0, fill=t["accent"], outline="")
        self.knob_imgs = {e: aa.circle(self.kd, t["knob"], t["card"], outline=t["accent"] if e else t["track"],
                                       ow=px(3)) for e in (True, False)}
        self.cap_imgs = {e: cap(t["accent"] if e else t["track"]) for e in (True, False)}
        self.knob = aa.image_item(self, 0, self.ty, self.knob_imgs[True])
        self.bind("<Button-1>", self._drag)
        self.bind("<B1-Motion>", self._drag)
        self.enabled = True
        self._draw()

    def set_enabled(self, enabled):
        self.enabled = enabled
        self.configure(cursor="hand2" if enabled else "arrow")
        self.itemconfigure(self.knob, image=self.knob_imgs[enabled])
        self.itemconfigure(self.fill_cap, image=self.cap_imgs[enabled])
        self.itemconfigure(self.fill, fill=self.t["accent"] if enabled else self.t["track"])

    def _x(self):
        return self.x1 + (self.x2 - self.x1) * (self.value - self.lo) / (self.hi - self.lo)

    def _draw(self):
        x = self._x()
        self.coords(self.fill, self.x1, self.ty - self.th // 2, x, self.ty - self.th // 2 + self.th)
        self.coords(self.knob, x, self.ty)
        self.itemconfigure(self.val_txt, text=self.fmt.format(self.value))

    def _drag(self, e):
        if not self.enabled:
            return
        f = min(1.0, max(0.0, (e.x - self.x1) / (self.x2 - self.x1)))
        v = round(self.lo + f * (self.hi - self.lo))
        if v != self.value:
            self.value = v
            self._draw()
            self.on_change(v)


class Meter(_Canvas):
    """Live input level (0..1) with an optional threshold mark: green below it, accent above."""

    def __init__(self, parent, t, text, width=360):
        h = px(40)
        super().__init__(parent, t, px(width), h)
        w = px(width)
        self.text = text
        self.title = self.create_text(0, px(10), text=text, anchor="w", fill=t["text"], font=font(10))
        self.val_txt = self.create_text(w, px(10), anchor="e", fill=t["muted"], font=font(9))
        self.ty, self.th = px(29), px(8)
        self.sub = None
        self.x1, self.x2 = self.th // 2 + 1, w - self.th // 2 - 1
        cap = lambda color: aa.circle(self.th, color, t["card"])  # noqa: E731
        aa.image_item(self, self.x1, self.ty, cap(t["track"]))
        aa.image_item(self, self.x2, self.ty, cap(t["track"]))
        top = self.ty - self.th // 2
        self.create_rectangle(self.x1, top, self.x2, top + self.th, fill=t["track"], outline="")
        self.caps = {k: cap(t[k]) for k in ("ok", "accent")}
        self.start = aa.image_item(self, self.x1, self.ty, self.caps["ok"])
        self.fill = self.create_rectangle(self.x1, top, self.x1, top + self.th, fill=t["ok"], outline="")
        self.end = aa.image_item(self, self.x1, self.ty, self.caps["ok"])
        self.mark = self.create_rectangle(0, 0, 0, 0, fill=t["text"], outline="", state="hidden")
        self.shown = None
        self.level = 0.0

    def set(self, level, marker=None, sub=None):
        if sub != self.sub:
            self.sub = sub
            self.itemconfigure(self.title, text="%s  ·  %s" % (self.text, sub) if sub else self.text)
        self.level = max(level, self.level * 0.85)   # fall back smoothly, like a VU meter
        x = self.x1 + (self.x2 - self.x1) * min(1.0, self.level)
        over = marker is not None and self.level >= marker
        key = (round(x), over, marker)
        if key == self.shown:
            return
        self.shown = key
        color = "accent" if over else "ok"
        top = self.ty - self.th // 2
        self.coords(self.fill, self.x1, top, x, top + self.th)
        self.coords(self.end, x, self.ty)
        self.itemconfigure(self.fill, fill=self.t[color])
        self.itemconfigure(self.start, image=self.caps[color])
        self.itemconfigure(self.end, image=self.caps[color])
        if marker is None:
            self.itemconfigure(self.mark, state="hidden")
            self.itemconfigure(self.val_txt, text="")
        else:
            mx = self.x1 + (self.x2 - self.x1) * marker
            self.coords(self.mark, mx - px(1), top - px(4), mx + px(1), top + self.th + px(4))
            self.itemconfigure(self.mark, state="normal")
            self.itemconfigure(self.val_txt, text="¡lleno!" if over else "")


def _dot(canvas, t, x, y, color, d=26):
    """Color dot with a thin ring, antialiased. Returns the canvas item."""
    return aa.image_item(canvas, x, y, aa.circle(px(d), color, t["card"], outline=t["border"], ow=px(2)))


def _set_dot(canvas, t, item, color, d=26):
    img = aa.circle(px(d), color, t["card"], outline=t["border"], ow=px(2))
    canvas.__dict__.setdefault("_aa_refs", []).append(img)
    canvas.itemconfigure(item, image=img)


def palette_popup(anchor, t, current, title, on_choose):
    """Popup with preset colors under `anchor`; 'Más colores…' opens the system color dialog."""
    pop = tk.Toplevel(anchor)
    pop.overrideredirect(True)
    pop.configure(bg=t["border"])
    inner = tk.Frame(pop, bg=t["card_hi"], padx=px(10), pady=px(10))
    inner.pack(padx=1, pady=1)
    size = px(30)

    def choose(color):
        pop.destroy()
        on_choose(color)

    def custom():
        pop.destroy()
        _rgb, hx = colorchooser.askcolor(color=current, title=title, parent=anchor.winfo_toplevel())
        if hx:
            on_choose(hx)

    for i, c in enumerate(PRESETS):
        cv = tk.Canvas(inner, width=size, height=size, bg=t["card_hi"], highlightthickness=0, cursor="hand2")
        cv.grid(row=i // 8, column=i % 8, padx=px(2), pady=px(2))
        ring = t["accent"] if c.lower() == current.lower() else t["border"]
        aa.image_item(cv, size / 2, size / 2, aa.circle(size - px(4), c, t["card_hi"], outline=ring, ow=px(2)))
        cv.bind("<Button-1>", lambda e, col=c: choose(col))
    more = tk.Label(inner, text="Más colores…", bg=t["card_hi"], fg=t["accent"], cursor="hand2",
                    font=(font(9)[0], 9, "underline"))
    more.grid(row=2, column=0, columnspan=8, pady=(px(6), 0))
    more.bind("<Button-1>", lambda e: custom())
    pop.update_idletasks()
    x = anchor.winfo_rootx() + anchor.winfo_width() - pop.winfo_reqwidth()
    y = anchor.winfo_rooty() + anchor.winfo_height() + px(4)
    pop.geometry("+%d+%d" % (x, y))
    pop.focus_force()

    def close_if_unfocused():
        try:
            if pop.winfo_exists() and pop.focus_get() is None:
                pop.destroy()
        except (KeyError, tk.TclError):
            pass

    pop.bind("<FocusOut>", lambda e: pop.after(50, close_if_unfocused))
    pop.bind("<Escape>", lambda e: pop.destroy())


class Swatch(_Canvas):
    """Label on the left, color dot on the right; click opens the palette."""

    def __init__(self, parent, t, text, color, on_pick, width=360):
        h = px(40)
        super().__init__(parent, t, px(width), h)
        self.color, self.on_pick, self.text = color, on_pick, text
        self.create_text(0, h / 2, text=text, anchor="w", fill=t["text"], font=font(10))
        x = px(width) - px(16)
        self.hex_txt = self.create_text(x - px(24), h / 2, anchor="e", fill=t["muted"], font=font(9))
        self.dot = _dot(self, t, x, h / 2, color)
        self.tag_bind(self.dot, "<Button-1>", self.open)
        self.tag_bind(self.hex_txt, "<Button-1>", self.open)
        self.hand_cursor(self.dot, self.hex_txt)
        self.itemconfigure(self.hex_txt, text=color.upper())

    def open(self, _e=None):
        palette_popup(self, self.t, self.color, self.text, self._picked)

    def _picked(self, color):
        self.color = color
        _set_dot(self, self.t, self.dot, color)
        self.itemconfigure(self.hex_txt, text=color.upper())
        self.on_pick(color)


class GradientRow(_Canvas):
    """Title + description; on the right: color dot, gradient preview, color dot.
    `reverse`: the light starts at the right end, so the start color's dot is drawn on the right."""

    def __init__(self, parent, t, text, sub, c1, c2, on_change, bar_fn, reverse=False, width=360):
        h = px(50)
        super().__init__(parent, t, px(width), h)
        self.c1, self.c2, self.on_change, self.bar_fn, self.reverse, self.text = c1, c2, on_change, bar_fn, reverse, text
        self.create_text(0, px(17), text=text, anchor="w", fill=t["text"], font=font(10))
        self.create_text(0, px(36), text=sub, anchor="w", fill=t["muted"], font=font(8))
        cy = h / 2
        right_x = px(width) - px(16)
        left_x = right_x - px(160)
        self.dot_l = _dot(self, t, left_x, cy, c1)
        self.dot_r = _dot(self, t, right_x, cy, c2)
        bx1, bx2 = left_x + px(22), right_x - px(22)
        seg = (bx2 - bx1) / 6
        self.segs = [self.create_rectangle(bx1 + seg * i, cy - px(4), bx1 + seg * (i + 1), cy + px(4), outline="")
                     for i in range(6)]
        self.tag_bind(self.dot_l, "<Button-1>", lambda e: self._pick("l"))
        self.tag_bind(self.dot_r, "<Button-1>", lambda e: self._pick("r"))
        self.hand_cursor(self.dot_l, self.dot_r)
        self._draw()

    def _draw(self):
        left, right = (self.c2, self.c1) if self.reverse else (self.c1, self.c2)
        _set_dot(self, self.t, self.dot_l, left)
        _set_dot(self, self.t, self.dot_r, right)
        bar = self.bar_fn(self.c1, self.c2)
        for item, c in zip(self.segs, bar[::-1] if self.reverse else bar):
            self.itemconfigure(item, fill=to_hex(c))

    def _pick(self, side):
        is_start = (side == "r") == self.reverse
        title = "%s · %s" % (self.text, "color inicial" if is_start else "color final")

        def done(color):
            if is_start:
                self.c1 = color
            else:
                self.c2 = color
            self._draw()
            self.on_change(self.c1, self.c2)
        palette_popup(self, self.t, self.c1 if is_start else self.c2, title, done)


class LedColorsRow(_Canvas):
    """Label + one clickable color dot per LED (numbered 1..n)."""

    def __init__(self, parent, t, text, colors, on_change, width=360):
        n = len(colors)
        h = px(84)
        super().__init__(parent, t, px(width), h)
        self.colors, self.on_change, self.text = list(colors), on_change, text
        self.create_text(0, px(12), text=text, anchor="w", fill=t["text"], font=font(10))
        gap = px(width) / n
        self.dots = []
        for i in range(n):
            cx, cy = gap * (i + 0.5), px(48)
            dot = _dot(self, t, cx, cy, self.colors[i], d=34)
            self.create_text(cx, cy + px(27), text="LED %d" % (i + 1), fill=t["muted"], font=font(7))
            self.tag_bind(dot, "<Button-1>", lambda e, k=i: self._pick(k))
            self.hand_cursor(dot)
            self.dots.append(dot)

    def _pick(self, i):
        def done(color):
            self.colors[i] = color
            _set_dot(self, self.t, self.dots[i], color, d=34)
            self.on_change(i, color)
        palette_popup(self, self.t, self.colors[i], "%s · LED %d" % (self.text, i + 1), done)


class Button(_Canvas):
    KINDS = ("primary", "ghost", "danger")

    def __init__(self, parent, t, text, command, kind="ghost", width=None, bg="card"):
        f = font(10, bold=(kind == "primary"))
        w = width or tk.font.Font(family=f[0], size=f[1], weight=f[2]).measure(text) + px(34)
        h = px(36)
        super().__init__(parent, t, w, h, bg_key=bg, cursor="hand2")
        base, hover, fg = {
            "primary": (t["accent"], blend(t["accent"], "#ffffff", 0.14), t["accent_text"]),
            "ghost": (t["card_hi"], t["border"], t["text"]),
            "danger": (t["card_hi"], blend(t["card_hi"], t["err"], 0.28), t["text"]),
        }[kind]
        outline = None if kind == "primary" else t["border"]
        self.imgs = {s: aa.pill(w, h, c, t[bg], outline=outline, ow=1, radius=px(10)) for s, c in
                     (("base", base), ("hover", hover))}
        self.bgimg = aa.image_item(self, 0, 0, self.imgs["base"], anchor="nw")
        self.create_text(w / 2, h / 2, text=text, fill=fg, font=f)
        self.bind("<Enter>", lambda e: self.itemconfigure(self.bgimg, image=self.imgs["hover"]))
        self.bind("<Leave>", lambda e: self.itemconfigure(self.bgimg, image=self.imgs["base"]))
        self.bind("<ButtonRelease-1>", lambda e: command())


class Segmented(_Canvas):
    """Pill with mutually exclusive options."""

    def __init__(self, parent, t, options, value, on_change, width=300):
        h = px(34)
        w = px(width)
        super().__init__(parent, t, w, h, cursor="hand2")
        self.options, self.value, self.on_change = options, value, on_change
        aa.image_item(self, 0, 0, aa.pill(w, h, t["card_hi"], t["card"], outline=t["border"], ow=1, radius=px(10)),
                      anchor="nw")
        self.seg_w = (w - px(8)) / len(options)
        self.sel = aa.image_item(self, 0, 0, aa.pill(int(self.seg_w), h - px(8), t["accent"], t["card_hi"],
                                                     radius=px(8)), anchor="nw")
        self.texts = [self.create_text(px(4) + self.seg_w * (i + 0.5), h / 2, text=text, font=font(9))
                      for i, (_k, text) in enumerate(options)]
        self.bind("<Button-1>", self._click)
        self._draw()

    def _draw(self):
        i = [k for k, _ in self.options].index(self.value)
        self.coords(self.sel, px(4) + self.seg_w * i, px(4))
        for j, item in enumerate(self.texts):
            self.itemconfigure(item, fill=self.t["accent_text"] if j == i else self.t["muted"])

    def _click(self, e):
        i = max(0, min(len(self.options) - 1, int((e.x - px(4)) // self.seg_w)))
        key = self.options[i][0]
        if key != self.value:
            self.value = key
            self._draw()
            self.on_change(key)


class ListItem(_Canvas):
    """Row of the effects list: name, description, 'Activo' badge; selected / hover states."""

    def __init__(self, parent, t, title, subtitle, on_click, width=270, height=56, icon=None):
        super().__init__(parent, t, px(width), px(height), cursor="hand2")
        self.w, self.h = px(width), px(height)
        self.selected = self.hover = self.active = False
        x = px(14)
        if icon:
            self.create_text(px(20), self.h / 2, text=icon, fill=t["muted"], font=font(13))
            x = px(40)
        self.title = self.create_text(x, self.h / 2 - px(9), text=title, anchor="w", fill=t["text"],
                                      font=font(10, bold=True))
        self.sub = self.create_text(x, self.h / 2 + px(10), text=subtitle, anchor="w", fill=t["muted"],
                                    font=font(8))
        bx = self.w - px(12)
        self.badge_pos = (bx - px(60), self.h / 2)
        self.badge = self.create_text(bx - px(30), self.h / 2, text="● Activo", fill=t["ok"],
                                      font=font(8, bold=True), state="hidden")
        self.bind("<Button-1>", lambda e: on_click())
        self.bind("<Enter>", lambda e: self._set(hover=True))
        self.bind("<Leave>", lambda e: self._set(hover=False))
        self._style()

    def _set(self, **kw):
        if any(getattr(self, k) != v for k, v in kw.items()):
            for k, v in kw.items():
                setattr(self, k, v)
            self._style()

    def set_selected(self, v):
        self._set(selected=v)

    def set_active(self, v):
        self._set(active=v)

    def _style(self):
        t = self.t
        self.delete("bg")
        if self.selected:
            fill = blend(t["card"], t["accent"], 0.16)
            aa.round_rect(self, 0, 0, self.w, self.h, px(10), fill, t["card"], outline=t["accent"], ow=px(2),
                          tags=("bg",))
        elif self.hover:
            fill = t["card_hi"]
            aa.round_rect(self, 0, 0, self.w, self.h, px(10), fill, t["card"], tags=("bg",))
        else:
            fill = t["card"]
        if self.active:
            img = aa.pill(px(60), px(22), blend(fill, t["ok"], 0.18), fill, radius=px(11))
            aa.image_item(self, *self.badge_pos, img, anchor="w", tags=("bg",))
        self.tag_lower("bg")
        self.itemconfigure(self.badge, state="normal" if self.active else "hidden")


class ScrollList(tk.Frame):
    """Vertical list with mouse-wheel scrolling and a slim scrollbar; add children to `.inner`."""

    def __init__(self, parent, t, width, height):
        super().__init__(parent, bg=t["card"])
        self.t = t
        self.cv = tk.Canvas(self, width=px(width), height=px(height), bg=t["card"], highlightthickness=0, bd=0)
        self.cv.pack(side="left", fill="both", expand=True)
        self.bar = tk.Canvas(self, width=px(8), height=px(height), bg=t["card"], highlightthickness=0, bd=0)
        self.bar.pack(side="left", fill="y", padx=(px(4), 0))
        self.inner = tk.Frame(self.cv, bg=t["card"])
        self.cv.create_window(0, 0, window=self.inner, anchor="nw")
        self.thumb = self.bar.create_rectangle(0, 0, 0, 0, fill=t["scroll"], outline="")
        self.inner.bind("<Configure>", self._update)
        for w in (self.cv, self.bar):
            w.bind("<Enter>", lambda e: self.bind_all("<MouseWheel>", self._wheel))
            w.bind("<Leave>", lambda e: self.unbind_all("<MouseWheel>"))
        self.bar.bind("<B1-Motion>", self._drag)
        self.bar.bind("<Button-1>", self._drag)

    def _update(self, _e=None):
        self.cv.configure(scrollregion=(0, 0, self.inner.winfo_reqwidth(), self.inner.winfo_reqheight()))
        self._draw_thumb()

    def _draw_thumb(self):
        top, bottom = self.cv.yview()
        h = int(self.bar.cget("height"))
        if bottom - top >= 0.999:
            self.bar.coords(self.thumb, 0, 0, 0, 0)
            return
        self.bar.coords(self.thumb, px(2), top * h, px(6), bottom * h)

    def _wheel(self, e):
        self.cv.yview_scroll(int(-e.delta / 120) * 2, "units")
        self._draw_thumb()

    def _drag(self, e):
        h = int(self.bar.cget("height"))
        top, bottom = self.cv.yview()
        self.cv.yview_moveto(max(0.0, min(1.0, e.y / h - (bottom - top) / 2)))
        self._draw_thumb()

    def see(self, widget):
        """Scroll so that `widget` (a child of inner) is visible."""
        if not (self.winfo_exists() and widget.winfo_exists()):
            return  # rebuilt in the meantime
        self.update_idletasks()
        total = max(1, self.inner.winfo_reqheight())
        y1, y2 = widget.winfo_y(), widget.winfo_y() + widget.winfo_height()
        top, bottom = (f * total for f in self.cv.yview())
        if y1 < top:
            self.cv.yview_moveto(y1 / total)
        elif y2 > bottom:
            self.cv.yview_moveto((y2 - (bottom - top)) / total)
        self._draw_thumb()


class StatusPill(_Canvas):
    def __init__(self, parent, t, width=230):
        w, h = px(width), px(32)
        super().__init__(parent, t, w, h, bg_key="bg")
        aa.image_item(self, 0, 0, aa.pill(w, h, t["card"], t["bg"], outline=t["border"], ow=1), anchor="nw")
        self.dot = aa.image_item(self, px(18), h / 2, aa.circle(px(10), t["muted"], t["card"]))
        self.txt = self.create_text(px(30), h / 2, anchor="w", fill=t["text"], font=font(9))

    def set(self, text, color_key):
        img = aa.circle(px(10), self.t[color_key], self.t["card"])
        self.__dict__.setdefault("_aa_refs", []).append(img)
        self.itemconfigure(self.dot, image=img)
        self.set_item(self.txt, text=text)


class Logo(_Canvas):
    def __init__(self, parent, t):
        s = px(46)
        super().__init__(parent, t, s, s, bg_key="bg")
        aa.round_rect(self, 0, 0, s, s, px(12), t["card"], t["bg"], outline=t["border"])
        cols = ["#00dc50", "#7ae628", "#c8e600", "#ffbe00", "#ff6e00", "#ff1e1e"]
        for i, c in enumerate(cols):
            aa.image_item(self, px(10.5) + i * px(5), s / 2, aa.circle(px(6), c, t["card"]))


class LightBar(_Canvas):
    """Simulated MDR1 box: grey body with the diffused light bar. The LEDs blend into one continuous line
    with a soft glow, like the real diffuser. Drawn as one small image scaled up by Tk."""

    RES_X, RES_Y = 120, 9

    def __init__(self, parent, t, n=6, width=520, height=110):
        w, h = px(width), px(height)
        super().__init__(parent, t, w, h)
        body = "#3b3e44" if t["name"] == "dark" else "#4a4d53"
        self.body_rgb = rgb(body)
        aa.round_rect(self, px(2), px(6), w - px(2), h - px(6), px(14), body, t["card"],
                      outline=blend(body, "#000000", 0.4))
        bevel = px(150)
        self.create_line(bevel, px(7), bevel - px(22), h - px(7), fill=blend(body, "#ffffff", 0.12), width=px(2))
        self.create_text(px(26), h - px(26), text="MDR1", anchor="w", fill=blend(body, "#ffffff", 0.55),
                         font=font(11, bold=True, display=True))
        zx = max(1, int((w - bevel - px(44)) // self.RES_X))
        zy = max(1, px(3))
        self.zoom = (zx, zy)
        self.small = tk.PhotoImage(width=self.RES_X, height=self.RES_Y)
        self.big = tk.PhotoImage(width=self.RES_X * zx, height=self.RES_Y * zy)
        self.create_image(w - px(22) - self.RES_X * zx, h / 2, image=self.big, anchor="w")
        spacing = self.RES_X / n
        sigma = spacing * 0.55
        centers = [spacing * (i + 0.5) for i in range(n)]
        self.weights = [[2.718281828 ** (-((x + 0.5 - c) ** 2) / (2 * sigma * sigma)) for c in centers]
                        for x in range(self.RES_X)]
        mid = self.RES_Y // 2
        self.vfalloff = [1.0 if y == mid else 0.85 * (1 - abs(y - mid) / (mid + 0.5)) ** 2.2 for y in range(self.RES_Y)]
        self.groove = [0.45 if y == mid else 0.0 for y in range(self.RES_Y)]  # unlit diffuser: dark line
        self.last = None
        self.set_colors([(0, 0, 0)] * n)

    def set_colors(self, colors):
        key = tuple(colors)
        if key == self.last:
            return
        self.last = key
        br, bg, bb = self.body_rgb
        profile = []
        for ws in self.weights:
            r = g = b = 0.0
            for wgt, (cr, cg, cb) in zip(ws, colors):
                r += wgt * cr
                g += wgt * cg
                b += wgt * cb
            profile.append((r, g, b))
        rows = []
        for f, dark in zip(self.vfalloff, self.groove):
            k = 1 - dark
            rows.append("{" + " ".join("#%02x%02x%02x" % (min(255, int(br * k + r * f)), min(255, int(bg * k + g * f)),
                                                          min(255, int(bb * k + b * f))) for r, g, b in profile) + "}")
        self.small.put(" ".join(rows))
        self.big.tk.call(self.big.name, "copy", self.small.name, "-zoom", *self.zoom)
