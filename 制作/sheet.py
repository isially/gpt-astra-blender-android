import sys
from pathlib import Path

from PIL import Image, ImageDraw

ts = sys.argv[3:]
w = int(sys.argv[1])
h = round(w * 9 / 16)
c = int(sys.argv[2])
im = Image.new("RGB", (w * c, h * ((len(ts) + c - 1) // c)), (35, 47, 56))
d = ImageDraw.Draw(im)
for i, t in enumerate(ts):
    file = (
        Path("审片/p" + t + ".png")
        if not t.startswith("@")
        else Path("制作/frames/%04d.png" % int(t[1:]))
    )
    a = Image.open(file).convert("RGBA").resize((w, h))
    im.paste(a, (i % c * w, i // c * h), a)
    d.text((i % c * w + 4, i // c * h + 4), t)
im.save("审片/check.jpg", quality=94)
