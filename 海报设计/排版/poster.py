from pathlib import Path
import os, sys, math
from PIL import Image, ImageFont, ImageDraw, ImageFilter, ImageChops
import numpy as np, cv2 as cv

os.chdir(Path(__file__).resolve().parent.parent)
cv.setNumThreads(4)
F = Path(os.getenv("ANDROID_FONTS", "../fonts"))
PL = F
fonts = {
    "an": F / "anton-latin-400-normal.ttf",
    "bb": F / "barlow-condensed-latin-800-normal.ttf",
    "bc": F / "barlow-condensed-latin-700-normal.ttf",
    "bx": F / "barlow-condensed-latin-900-normal.ttf",
    "bs": F / "barlow-semi-condensed-latin-800-normal.ttf",
    "cn": PL / "NotoSansSC-Bold.ttf",
    "cb": PL / "NotoSansSC-Black.ttf",
    "cm": PL / "NotoSansSC-Medium.ttf",
    "mont": PL / "montserrat/Montserrat-ExtraBold.ttf",
}
white = (250, 248, 241)
ice = (224, 231, 237)
orange = (255, 124, 38)
pearl = (255, 247, 229)
zh = "科幻机器人装配动画展示"
title = "GPT-6.3 Astra × Blender｜" + zh
S = 2
R = Image.Resampling.LANCZOS


def dim(x):
    return max(1, round(x * S))


def getpng(n):
    a = Image.open("../精修/whale.png" if n == "whale" else "素材/" + n + ".png").convert("RGBA")
    return a.crop(a.getbbox())


def fill(a, c):
    f = Image.new("RGBA", a.size, c)
    f.putalpha(a.getchannel("A"))
    return f


openai = fill(getpng("OpenAI-Blossom"), white)
blender = getpng("blender")
whale = getpng("whale")


def asset(a, w=None, h=None):
    if w is None:
        w = h * a.width / a.height
    if h is None:
        h = w * a.height / a.width
    return a.resize((dim(w), dim(h)), R)


def letters(label, key, clr=white, w=None, h=None, k=0):
    fs = round(max(190, (h or 70) * 2.2))
    f = ImageFont.truetype(str(fonts[key]), fs)
    tracking = k * fs / 1000
    position = 0
    mask = Image.new(
        "L", (math.ceil(f.getlength(label) + fs * 1.5 + len(label) * max(tracking, 0)), 2 * fs)
    )
    pen = ImageDraw.Draw(mask)
    if k:
        for i, ch in enumerate(label):
            pen.text((fs * 0.25 + position, fs * 0.12), ch, font=f, fill=255)
            position += f.getlength(ch) + tracking
    else:
        pen.text((fs * 0.25, fs * 0.12), label, font=f, fill=255)
    mask = mask.crop(mask.getbbox())
    a = Image.new("RGBA", mask.size, clr)
    a.putalpha(mask)
    return asset(a, w, h)


def place(base, layer, x, y):
    base.alpha_composite(layer, (round(x * S), round(y * S)))


def cross(base, cx, cy, size, thick, clr):
    d = ImageDraw.Draw(base)
    r = size * 0.5
    for k in (-1, 1):
        d.line(
            ((cx - r) * S, (cy - r * k) * S, (cx + r) * S, (cy + r * k) * S),
            fill=clr,
            width=round(thick * S),
        )


def rule(base, x, y, n, clr, thick=1.5):
    ImageDraw.Draw(base).rectangle([x * S, y * S, (x + n) * S, (y + thick) * S], fill=clr)


def lockup(base, x, y, s):
    place(base, asset(whale, h=s), x, y)
    place(base, letters("好白一只鲸", "cn", pearl, h=s * 0.53, k=46), x + s * 0.78, y + s * 0.244)


def art(is4):
    stem = "四比三延展" if is4 else "装配局部"
    art = Image.open("素材/" + stem + ".生成原图.png").convert("RGB")
    return art


def adjust(a, is4, how=1):
    if is4:
        return a
    sc = 0.942 if how == 1 else 0.97
    x = round(1536 - 1536 * sc - 21)
    y = round(864 - 864 * sc)
    m = np.float32([[sc, 0, x], [0, sc, y]])
    b = cv.warpAffine(
        np.asarray(a), m, (1536, 864), flags=cv.INTER_LANCZOS4, borderMode=cv.BORDER_REFLECT_101
    )
    b[: y - 6] = cv.GaussianBlur(b[: y - 6], (0, 0), 4)
    return Image.fromarray(b)


def layout(is4, kind):
    H = 1152 if is4 else 864
    base = Image.new("RGBA", (1536 * S, H * S))
    x = 64 if is4 else 62
    y = 246 if is4 else 169
    w = 534 if is4 else 508
    if kind in (1, 2):
        y = 228 if is4 else 154
        place(base, asset(openai, h=95), x, y)
        cross(base, x + 143, y + 48, 28, 5.5, ice)
        place(base, asset(blender, h=90), x + 191, y + 3)
        y += 136 if is4 else 129
        h = round(w * 0.166)
        if kind == 1:
            place(base, letters("GPT-6.3 ASTRA", "an", white, w=w, h=h, k=-4), x, y)
        else:
            place(base, letters("GPT-6.3", "an", white, w=w * 0.526, h=h, k=-4), x, y)
            place(base, letters("ASTRA", "an", orange, w=w * 0.433, h=h, k=-4), x + w * 0.567, y)
        y += h + 20
        place(base, letters("BLENDER", "an", white, w=w, h=w * 0.263, k=-4), x, y)
        y += w * 0.263 + 36
        place(base, letters(zh, "cn", white, w=w, h=41, k=83), x, y)
        lockup(base, x, H - (118 if is4 else 104), 58)
    if kind in (3, 4):
        y = 206 if is4 else 114
        ah = 129 if is4 else 118
        place(base, asset(openai, h=ah * 0.968), x, y + 1)
        place(base, letters("GPT-6.3", "an", white, w=w - ah - 19, h=ah, k=-7), x + ah + 19, y)
        y += ah + 23
        place(
            base,
            letters("ASTRA", "an", orange if kind == 3 else white, w=w - 66, h=ah * 1.28, k=-3),
            x,
            y,
        )
        cross(base, x + w - 25, y + ah * 1.28 - 27, 42, 10, white if kind == 3 else orange)
        y += ah * 1.28 + 23
        place(base, asset(blender, w=125), x - 2, y + 5)
        place(base, letters("BLENDER", "an", white, w=w - 145, h=ah * 0.89, k=-3), x + 145, y)
        y += ah * 0.89 + 40
        place(base, letters(zh, "cn", white, w=w, h=41, k=83), x, y)
        lockup(base, x, H - (118 if is4 else 104), 58)
    if kind == 5:
        y = 225 if is4 else 117
        place(base, asset(openai, h=86), x, y)
        cross(base, x + 132, y + 43, 24, 5, ice)
        place(base, asset(blender, h=82), x + 176, y + 2)
        y += 126
        place(base, letters("GPT-6.3", "bs", white, w=w, h=w * 0.198, k=-28), x, y)
        y += w * 0.198 + 15
        place(base, letters("ASTRA", "bs", orange, w=w, h=w * 0.223, k=-30), x, y)
        y += w * 0.223 + 15
        place(base, letters("BLENDER", "bs", white, w=w, h=w * 0.186, k=-32), x, y)
        y += w * 0.186 + 36
        place(base, letters(zh, "cn", white, w=w, h=42, k=70), x, y)
        lockup(base, x, H - (118 if is4 else 104), 58)
    if kind == 6:
        y = 316 if is4 else 205
        place(base, asset(openai, h=94), x + 6, y + 2)
        place(base, letters("GPT-6.3 Astra", "an", white, w=w - 127, h=82, k=0), x + 127, y + 8)
        y += 124
        rule(base, x + 8, y + 21, 82, orange, 3)
        cross(base, x + w / 2, y + 21, 30, 6, orange)
        rule(base, x + 8, y + 21, w / 2 - 44, white + (120,), 1)
        rule(base, x + w / 2 + 36, y + 21, w / 2 - 36, white + (120,), 1)
        y += 68
        place(base, asset(blender, w=112), x, y + 14)
        place(base, letters("BLENDER", "an", white, w=w - 127, h=112, k=-7), x + 127, y)
        y += 163
        place(base, letters(zh, "cn", white, w=w, h=42, k=73), x, y)
        lockup(base, x, H - (118 if is4 else 104), 58)
    return base


if __name__ == "__main__":
    a = adjust(art(False), False)
    res = Image.new("RGB", (720, 405))
    for k, kind in enumerate([1, 2, 3, 5]):
        top = layout(False, kind)
        thumb = a.resize((720, 405), R).convert("RGBA")
        thumb.alpha_composite(top.resize(thumb.size, R))
        res.paste(thumb.resize((360, 202), R), (k % 2 * 360, k // 2 * 203))
    res.save("预览/type.jpg", quality=90)
