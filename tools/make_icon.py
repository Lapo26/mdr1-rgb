"""Build-time helper: draws assets/mdr1_rgb.ico (needs Pillow)."""
import os
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "assets", "mdr1_rgb.ico")
S = 256
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle([8, 40, S - 8, S - 40], radius=36, fill=(24, 26, 32, 255), outline=(70, 74, 86, 255), width=6)
colors = [(0, 220, 80), (90, 230, 40), (200, 230, 0), (255, 190, 0), (255, 110, 0), (255, 30, 30)]
glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
g = ImageDraw.Draw(glow)
step = (S - 56) / 6
for i, c in enumerate(colors):
    cx = 28 + step * (i + 0.5)
    g.ellipse([cx - 22, S / 2 - 22, cx + 22, S / 2 + 22], fill=c + (200,))
glow = glow.filter(ImageFilter.GaussianBlur(10))
img = Image.alpha_composite(img, glow)
d = ImageDraw.Draw(img)
for i, c in enumerate(colors):
    cx = 28 + step * (i + 0.5)
    d.ellipse([cx - 13, S / 2 - 13, cx + 13, S / 2 + 13], fill=c + (255,))
img.save(OUT, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("ok", OUT)
