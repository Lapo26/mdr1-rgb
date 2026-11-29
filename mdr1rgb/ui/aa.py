"""Antialiased shapes for Tk canvases.

Tk draws ovals and curves without antialiasing, which looks jagged on modern displays. These helpers
render shapes once into small images using per-pixel coverage of a signed distance function, blended
against the color behind them; pixels fully outside are transparent. Images are cached by
(shape, size, colors), so redrawing or recoloring a widget is cheap.
"""
import math
import tkinter as tk

from .theme import rgb, to_hex

_cache = {}


def _sdf_round_rect(x, y, w, h, r):
    """Signed distance from (x, y) to a w x h rounded rectangle at the origin (negative inside)."""
    qx = abs(x - w / 2) - (w / 2 - r)
    qy = abs(y - h / 2) - (h / 2 - r)
    outside = math.hypot(max(qx, 0.0), max(qy, 0.0))
    return outside + min(max(qx, qy), 0.0) - r


def _render(key, w, h, sdf, fill, outline, ow, bg):
    if key in _cache:
        return _cache[key]
    img = tk.PhotoImage(width=w, height=h)
    f = rgb(fill) if fill else None
    o = rgb(outline) if outline else None
    b = rgb(bg)
    rows, transparent = [], []
    for y in range(h):
        row = []
        for x in range(w):
            d = sdf(x + 0.5, y + 0.5)
            outer = min(1.0, max(0.0, 0.5 - d))
            if outer <= 0:
                row.append(bg)
                transparent.append((x, y))
                continue
            inner = min(1.0, max(0.0, 0.5 - (d + ow))) if o else outer
            ring = outer - inner
            fill_amt = inner if f else 0.0
            color = [bv * (1 - outer) for bv in b]
            if f:
                color = [c + fv * fill_amt for c, fv in zip(color, f)]
            if o:
                color = [c + ov * ring for c, ov in zip(color, o)]
            if not f:  # outline only: inside shows the background
                color = [c + bv * inner for c, bv in zip(color, b)]
            row.append(to_hex(color))
        rows.append("{" + " ".join(row) + "}")
    img.put(" ".join(rows))
    for x, y in transparent:
        img.tk.call(img.name, "transparency", "set", x, y, 1)
    _cache[key] = img
    return img


def circle(diameter, fill, bg, outline=None, ow=0):
    """Image of a circle (optionally with a ring of width `ow` in `outline`)."""
    d = int(diameter)
    r = d / 2
    key = ("circle", d, fill, outline, ow, bg)
    return _render(key, d, d, lambda x, y: math.hypot(x - r, y - r) - r, fill, outline, ow, bg)


def pill(w, h, fill, bg, outline=None, ow=0, radius=None):
    w, h = int(w), int(h)
    r = h / 2 if radius is None else radius
    key = ("pill", w, h, r, fill, outline, ow, bg)
    return _render(key, w, h, lambda x, y: _sdf_round_rect(x, y, w, h, r), fill, outline, ow, bg)


def _corner(r, quadrant, fill, outline, ow, bg):
    """r x r image of one corner of a rounded rectangle; quadrant in 'nw', 'ne', 'sw', 'se'."""
    r = int(r)
    big = 2 * r + 2  # corner cut out of a rounded square
    ox = 0 if quadrant[1] == "w" else big - r
    oy = 0 if quadrant[0] == "n" else big - r
    key = ("corner", r, quadrant, fill, outline, ow, bg)
    return _render(key, r, r, lambda x, y: _sdf_round_rect(x + ox, y + oy, big, big, r), fill, outline, ow, bg)


def round_rect(canvas, x1, y1, x2, y2, r, fill, bg, outline=None, ow=1, tags=()):
    """Draw an antialiased rounded rectangle: 4 corner images + plain rectangles. Returns the item ids."""
    x1, y1, x2, y2, r = int(x1), int(y1), int(x2), int(y2), int(max(1, r))
    items = []
    refs = canvas.__dict__.setdefault("_aa_refs", [])
    for q, (cx, cy) in {"nw": (x1, y1), "ne": (x2 - r, y1), "sw": (x1, y2 - r), "se": (x2 - r, y2 - r)}.items():
        img = _corner(r, q, fill, outline, ow if outline else 0, bg)
        refs.append(img)
        items.append(canvas.create_image(cx, cy, image=img, anchor="nw", tags=tags))
    items.append(canvas.create_rectangle(x1 + r, y1, x2 - r, y2, fill=fill, outline="", tags=tags))
    items.append(canvas.create_rectangle(x1, y1 + r, x1 + r, y2 - r, fill=fill, outline="", tags=tags))
    items.append(canvas.create_rectangle(x2 - r, y1 + r, x2, y2 - r, fill=fill, outline="", tags=tags))
    if outline:
        for coords in ((x1 + r, y1, x2 - r, y1 + ow), (x1 + r, y2 - ow, x2 - r, y2),
                       (x1, y1 + r, x1 + ow, y2 - r), (x2 - ow, y1 + r, x2, y2 - r)):
            items.append(canvas.create_rectangle(*coords, fill=outline, outline="", tags=tags))
    return items


def image_item(canvas, x, y, img, anchor="center", tags=()):
    canvas.__dict__.setdefault("_aa_refs", []).append(img)
    return canvas.create_image(x, y, image=img, anchor=anchor, tags=tags)
