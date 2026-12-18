import os
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

os.chdir(Path(__file__).parent)
random.seed(7)
wh = Image.open("../精修/whale.png").convert("RGBA")
cream = "#fff7dc"
ink = "#131b21"
amber = "#ff6813"


def new():
    global img, d
    img = Image.new("RGBA", (1024, 1024))
    d = ImageDraw.Draw(img)


def logo(x, y, h):
    a = wh.resize((round(h * wh.width / wh.height), h), Image.Resampling.LANCZOS)
    img.alpha_composite(a, (x - a.width // 2, y - h // 2))


def txt(x, y, t, size, c=cream, font="arialbd"):
    f = ImageFont.truetype(
        str(Path(os.environ.get("ANDROID_FONTS", "../fonts")) / (font + ".ttf")), size
    )
    d.text((x, y), t, font=f, fill=c, anchor="mm")


def bars(x, y, w, h, c):
    while w > 10:
        s = random.choice([3, 5, 8, 12])
        d.rectangle((x, y, x + s, y + h), c)
        x += s + 5
        w -= s + 5


def save(n):
    a = img
    if n == "arm":
        a = img.resize((454, 1024)).crop((-285, 0, 739, 1024))
    if n == "case":
        a = img.resize((686, 1550)).crop((-169, 263, 855, 1287))
    if n in ["chest", "number"]:
        b = img.resize((1536, 1024), Image.Resampling.LANCZOS)
        a = b.crop((256, 0, 1280, 1024))
    a.save(n + ".png")


new()
logo(496, 495, 522)
txt(492, 838, "W H A L E     /     0 7", 32)
d.rectangle((220, 206, 231, 583), ink)
d.rectangle((238, 206, 245, 583), ink)
for i in range(8):
    d.rectangle((764, 332 + 42 * i, 802 if i % 4 == 0 else 784, 341 + 42 * i), cream)
save("chest")
new()
txt(530, 466, "07", 345, ink, "ARIALNB")
txt(530, 636, "A S T R A    •    M K   I I", 27, ink)
bars(376, 706, 312, 40, ink)
for i in range(3):
    d.polygon(
        [(250 + 41 * i, 811), (275 + 41 * i, 783), (299 + 41 * i, 783), (274 + 41 * i, 811)], cream
    )
save("number")
new()
logo(512, 534, 414)
d.rectangle((228, 226, 794, 244), ink)
d.rectangle((228, 254, 794, 261), ink)
txt(506, 816, "0 7    /    A", 36)
save("crown")
new()
txt(510, 520, "07", 284, ink, "ARIALNB")
d.rectangle((387, 647, 630, 664), cream)
txt(506, 725, "M O T I O N", 26, ink)
save("pauldron")
new()
for x in range(180, 790, 118):
    d.polygon([(x, 320), (x + 70, 320), (x + 3, 644), (x - 67, 644)], ink)
txt(480, 748, "S E R V O    /    0 7", 56, ink)
save("stripe")
new()
txt(490, 475, "A S T R A", 126, ink)
txt(490, 640, "H Y D R A U L I C S     /     R 7", 47, ink)
bars(268, 285, 456, 70, ink)
save("arm")
new()
txt(500, 480, "W H A L E    /    0 7", 90, cream)
txt(500, 686, "S Y N T H E T I C     S Y S T E M S", 38, cream)
save("case")
