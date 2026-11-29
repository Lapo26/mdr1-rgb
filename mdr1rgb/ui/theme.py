"""Colors, fonts and display scale."""
import ctypes
import tkinter as tk
import tkinter.font
import winreg

DARK = {
    "name": "dark", "bg": "#0d0f13", "card": "#161920", "card_hi": "#1d212a", "border": "#262b36",
    "text": "#e9ecf2", "muted": "#8a92a3", "accent": "#5b8cff", "accent_text": "#ffffff",
    "track": "#2b303b", "knob": "#ffffff", "ok": "#3ddc84", "warn": "#ffb020", "err": "#ff5470",
    "led_ring": "#2b303b", "scroll": "#3a404d",
}
LIGHT = {
    "name": "light", "bg": "#eef1f6", "card": "#ffffff", "card_hi": "#f3f5f9", "border": "#dde2ea",
    "text": "#151922", "muted": "#687387", "accent": "#2f6fed", "accent_text": "#ffffff",
    "track": "#dce1ea", "knob": "#ffffff", "ok": "#18a957", "warn": "#d98a00", "err": "#e5484d",
    "led_ring": "#3a3f4a", "scroll": "#c5cbd6",
}

FONT = "Segoe UI Variable Text"
FONT_DISPLAY = "Segoe UI Variable Display"
_scale = 1.0


def init(root):
    """Call once after creating the Tk root."""
    global FONT, FONT_DISPLAY, _scale
    _scale = root.winfo_fpixels("1i") / 96
    if FONT not in set(tkinter.font.families(root)):
        FONT = FONT_DISPLAY = "Segoe UI"


def px(v):
    """Logical pixels (at 100 % display scale) -> real pixels."""
    return round(v * _scale)


def font(size, bold=False, display=False):
    return (FONT_DISPLAY if display else FONT, size, "bold" if bold else "normal")


def system_theme():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
            return LIGHT if winreg.QueryValueEx(k, "AppsUseLightTheme")[0] else DARK
    except OSError:
        return DARK


def pick(preference):
    return DARK if preference == "dark" else LIGHT if preference == "light" else system_theme()


def dark_title_bar(window, dark):
    """Windows 10 20H1+/11: title bar matching the theme."""
    try:
        window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
        value = ctypes.c_int(1 if dark else 0)
        for attr in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE (current / older builds)
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(value), 4) == 0:
                break
    except (AttributeError, OSError):
        pass


def rgb(hex_color):
    return tuple(int(hex_color[i:i + 2], 16) for i in (1, 3, 5))


def to_hex(c):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(round(v)))) for v in c)


def blend(c1, c2, t):
    """Mix two '#rrggbb' colors (t = 0 -> c1, 1 -> c2)."""
    a, b = rgb(c1), rgb(c2)
    return to_hex(x + (y - x) * t for x, y in zip(a, b))


__all__ = ["DARK", "LIGHT", "init", "px", "font", "pick", "dark_title_bar", "blend", "rgb", "to_hex", "tk"]
