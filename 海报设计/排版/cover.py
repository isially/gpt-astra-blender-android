from poster import *
import poster as p
import json, hashlib


def extra(base, x, y, w, kind, is4):
    def put(a, dx, dy):
        place(base, a, x + dx, y + dy)

    logo = 103 if is4 else 95
    put(asset(openai, h=logo), 0, 0)
    cross(base, x + logo * 1.527, y + logo * 0.505, logo * 0.31, 6, white)
    put(asset(blender, h=logo * 0.96), logo * 2.02, logo * 0.023)
    y += logo + (48 if is4 else 37)
    if kind == "A":
        put(letters("GPT-6.3", "an", white, w=w * 0.527, h=w * 0.18, k=-8), 0, 0)
        put(letters("ASTRA", "an", orange, w=w * 0.435, h=w * 0.18, k=-6), w * 0.565, 0)
        y += w * 0.18 + 21
        put(letters("BLENDER", "an", white, w=w, h=w * 0.238, k=-4), 0, 0)
        y += w * 0.238
    if kind == "B":
        put(letters("GPT-6.3", "bs", white, w=w, h=w * 0.209, k=-24), 0, 0)
        y += w * 0.209 + 16
        put(letters("ASTRA", "bs", orange, w=w, h=w * 0.231, k=-24), 0, 0)
        y += w * 0.231 + 16
        put(letters("BLENDER", "bs", white, w=w, h=w * 0.191, k=-26), 0, 0)
        y += w * 0.191
    if kind == "E":
        put(letters("GPT-6.3", "an", white, w=w * 0.553, h=w * 0.189, k=-6), 0, 0)
        put(letters("Astra", "an", orange, w=w * 0.41, h=w * 0.189, k=0), w * 0.59, 0)
        y += w * 0.189 + 22
        put(letters("Blender", "an", white, w=w, h=w * 0.272, k=2), 0, 0)
        y += w * 0.272
    if kind == "F":
        put(letters("GPT-6.3", "bs", white, w=w * 0.574, h=w * 0.138, k=-20), 0, 0)
        put(letters("Astra", "bs", orange, w=w * 0.389, h=w * 0.138, k=-10), w * 0.61, 0)
        y += w * 0.138 + 23
        put(letters("Blender", "bs", white, w=w, h=w * 0.241, k=-24), 0, 0)
        y += w * 0.241
    if kind == "C":
        put(letters("GPT-6.3", "an", white, w=w * 0.556, h=w * 0.188, k=-7), 0, 0)
        put(letters("Astra", "an", orange, w=w * 0.408, h=w * 0.188, k=-5), w * 0.592, 0)
        y += w * 0.188 + 19
        put(letters("Blender", "bs", white, w=w, h=w * 0.213, k=-30), -1, 0)
        y += w * 0.213
    if kind == "D":
        put(letters("GPT-6.3", "bb", white, w=w * 0.526, h=w * 0.164, k=-12), 0, 0)
        put(letters("ASTRA", "bb", orange, w=w * 0.437, h=w * 0.164, k=-12), w * 0.564, 0)
        y += w * 0.164 + 19
        put(letters("BLENDER", "bb", white, w=w, h=w * 0.211, k=-14), 0, 0)
        y += w * 0.211
    y += 46 if is4 else 36
    put(letters(zh, "cn", white, w=w, h=w * 0.081, k=80), 0, 0)
    return y + w * 0.081


def type_layers(is4, kind):
    H = 1152 if is4 else 864
    title_layer = Image.new("RGBA", (1536 * p.S, H * p.S))
    sig = Image.new("RGBA", title_layer.size)
    x = 63 if is4 else 61
    w = 544 if is4 else 519
    initial = {
        "A": (155, 250),
        "B": (98, 185),
        "C": (158, 243),
        "D": (168, 266),
        "E": (146, 230),
        "F": (177, 264),
    }[kind][int(is4)]
    last = extra(title_layer, x, initial, w, kind, is4)
    lockup(sig, x, H - (129 if is4 else 109), 64 if is4 else 58)
    return title_layer, sig


def ink_art(b, is4, S, save=False):
    x0, y0 = (0, 0) if is4 else (68, 50)
    sc = 1 if is4 else 0.942
    # Each UV pair anchors the print to the orange plate rather than to the frame.
    stamps = [
        (
            "盔",
            np.array([[969, 76], [1027, 89], [1014, 173], [958, 161]], np.float32),
            [0.926, 90.6, 86.2],
            0.055,
        ),
        (
            "胸",
            np.array([[901, 545], [950, 555], [941, 625], [897, 614]], np.float32),
            [0.933, 84.6, 78.6],
            0.026,
        ),
    ]
    saved = {}
    for label, pts, transform, bend in stamps:
        if is4:
            r, dx, dy = transform
            pts = pts * r + np.array([dx, dy], np.float32)
        pts = (pts * sc + np.array([x0, y0], np.float32)) * S
        lo = np.floor(pts.min(0) - 6 * S).astype(int)
        hi = np.ceil(pts.max(0) + 6 * S).astype(int)
        x, y = lo
        w, h = hi - lo
        patch = b[y : y + h, x : x + w, :].astype(np.float32)
        m = cv.getPerspectiveTransform(
            (pts - lo).astype(np.float32), np.array([[0, 0], [1, 0], [1, 1], [0, 1]], np.float32)
        )
        coords = np.stack(
            np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)), axis=-1
        )
        uv = cv.perspectiveTransform(coords, m)
        u, v = uv[:, :, 0], uv[:, :, 1]
        v += bend * (1 - 4 * (u - 0.5) ** 2)
        u -= 0.022 * np.sin(v * np.pi)
        mapimg = np.array(whale.getchannel("A"))
        mask = cv.remap(
            mapimg,
            u * mapimg.shape[1],
            v * mapimg.shape[0],
            cv.INTER_LINEAR,
            borderMode=cv.BORDER_CONSTANT,
        )
        mask = cv.GaussianBlur(mask, (0, 0), 0.32 * S).astype(np.float32) / 255.0
        # Remove only the heaviest pre-existing scuffs under the ink, retaining nearby paint texture.
        weight = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v))
        soft = np.clip((weight + 0.10) / 0.18, 0, 1)
        soft *= np.clip((np.minimum(u, 1 - u) + 0.055) * 14, 0, 1)
        blur = cv.medianBlur(
            cv.GaussianBlur(patch.astype("uint8"), (0, 0), 0.45 * S), 2 * int(5.6 * S) + 1
        ).astype("float32")
        texture = patch - cv.GaussianBlur(patch, (0, 0), 0.77 * S)
        clean = blur + np.clip(texture, -6, 6)
        tone = np.max(np.abs(blur - patch), axis=2)
        heal = (np.clip((tone - 8) / 16, 0, 1) * soft)[:, :, None] * 0.92
        patch = patch + (clean - patch) * heal
        r, g, bl = cv.split(patch)
        hi_detail = g - cv.GaussianBlur(g, (0, 0), 1.8 * S)
        gloss = np.maximum(0, bl - 55) * 0.51 + np.maximum(g - 146, 0) * 0.29
        grit = np.clip(1 - (np.abs(hi_detail) - 22) * 0.009, 0.77, 1)
        color = (
            np.stack((r * 0.057 + 7, g * 0.071 + 12, bl * 0.082 + 17), axis=2)
            + (gloss + hi_detail * 0.18)[:, :, None]
        )
        mask = mask * grit * np.clip((r - bl - 8) * 0.022, 0, 1) * 0.989
        if save:
            Image.fromarray(np.clip(patch + 0.5, 0, 255).astype("uint8")).save(
                save / ("漆面修复_" + label + ".png")
            )
        patch = patch + (color - patch) * mask[:, :, None]
        b[y : y + h, x : x + w, :] = np.clip(patch + 0.5, 0, 255).astype("uint8")
        if save:
            layer = Image.fromarray(
                np.dstack(
                    (np.clip(color, 0, 255).astype(np.uint8), np.round(mask * 255).astype("uint8"))
                )
            )
            layer.save(save / ("印花_" + label + ".png"))
            saved[label] = [int(x), int(y)]
    if save:
        (save / "印花位置.json").write_text(
            json.dumps(saved, ensure_ascii=False, indent=2), encoding="utf8"
        )
    return b


def bg(is4, s=2, save=False):
    a = np.array(art(is4))
    if not is4:
        # Extend atmosphere outside camera gate without duplicating the aerial or muzzle.
        pad = 96
        ext = cv.copyMakeBorder(a, pad, 0, pad, pad, cv.BORDER_REFLECT_101)
        m = np.zeros(ext.shape[:2], np.uint8)
        m[:pad, 854:929] = 255
        ext = cv.inpaint(ext, m, 6, cv.INPAINT_TELEA)
        mask = np.zeros(ext.shape[:2], np.float32)
        mask[:pad] = np.clip((np.arange(pad)[::-1, None] + 2) / 28, 0, 1)
        mask[:, : pad + 2] = np.maximum(
            mask[:, : pad + 2], np.clip((np.arange(pad + 2)[::-1] + 1) / 34, 0, 1)
        )
        mask[:, -pad - 7 :] = np.maximum(
            mask[:, -pad - 7 :], np.clip((np.arange(pad + 7) + 1) / 40, 0, 1)
        )
        outer = cv.GaussianBlur(ext, (0, 0), 10)
        ext = np.clip(ext + (outer.astype(np.float32) - ext) * mask[:, :, None], 0, 255).astype(
            np.uint8
        )
        mat = np.float32([[0.942, 0, 68 - 0.942 * pad], [0, 0.942, 50 - 0.942 * pad]]) * s
        a = cv.warpAffine(
            ext, mat, (1536 * s, 864 * s), flags=cv.INTER_LANCZOS4, borderMode=cv.BORDER_REPLICATE
        )
    else:
        a = cv.resize(a, (1536 * s, 1152 * s), interpolation=cv.INTER_LANCZOS4)
    a = a.astype("float32")
    H, W = a.shape[:2]
    # Shape a restrained graphite to champagne gradient behind the front of the gun.
    gray = cv.cvtColor(a, cv.COLOR_RGB2GRAY)
    x = np.arange(W, dtype="float32")[None, :] / W
    y = np.arange(H, dtype="float32")[:, None] / H
    k = np.clip((0.44 - x) / 0.18, 0, 1)
    v = np.clip(((x - 0.61) / 0.73) ** 2 + ((y - 0.41) / 0.91) ** 2, 0, 1)
    lum = np.clip(gray / 255, 0, 1)
    blue = (1 - lum) * np.minimum(1, lum * 12)
    warm = np.clip((a[:, :, 0] - a[:, :, 2] - 36) / 85, 0, 1)
    key = np.exp(-((x - 0.885) ** 2 / 0.043 + (y - 0.364) ** 2 / 0.157))
    sat = a - gray[..., None]
    l = gray + (lum * (1 - lum)) * (12 + 26 * (lum - 0.48))
    l = l * (1 - 0.135 * v - 0.058 * k) + lum * (1 - lum) * key * 38
    gl = cv.GaussianBlur(np.maximum(gray - 176, 0), (0, 0), 4 * s) * 0.105
    detail = (gray - cv.GaussianBlur(gray, (0, 0), 0.86 * s)) * 0.20 + (
        gray - cv.GaussianBlur(gray, (0, 0), 6 * s)
    ) * 0.08
    l = l + gl + np.clip(detail, -10, 10)
    lighting = (blue * (1 - warm))[:, :, None] * np.array([-2.1, 1.1, 4.3], np.float32)
    a = l[:, :, None] + sat * (1.02 + 0.063 * warm - 0.26 * key * (1 - warm))[:, :, None] + lighting
    a += np.array([5.1, 2.2, -1.5], np.float32) * warm[:, :, None]
    a += np.random.default_rng(4383).normal(0, 0.65, (H, W)).astype("float32")[:, :, None]
    b = np.clip(a + 0.5, 0, 255).astype(np.uint8)
    if save:
        Image.fromarray(b).save(save / "调色底图.png")
    b = ink_art(b, is4, s, save)
    return Image.fromarray(b).convert("RGBA")


def tests():
    a = bg(False)
    res = Image.new("RGB", (700, 394))
    for i, key in enumerate("AEFB"):
        top, sig = type_layers(False, key)
        j = a.copy()
        j.alpha_composite(top)
        j.alpha_composite(sig)
        res.paste(j.resize((350, 197), R), (i % 2 * 350, i // 2 * 197))
    res.save("预览/look.jpg", quality=91)
    b = Image.new("RGB", (512, 180))
    for i, (x, y) in enumerate([(988, 132), (921, 585)]):
        x, y = round((x * 0.942 + 68) * 2), round((y * 0.942 + 50) * 2)
        b.paste(a.crop((x - 104, y - 120, x + 104, y + 120)).resize((155, 180), R), (i * 158, 0))
    b.crop((0, 0, 313, 180)).save("预览/ink.jpg", quality=91)


if __name__ == "__main__":
    tests()
