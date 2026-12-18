from paint import *
from functools import lru_cache
from PIL import ImageChops

cv.setNumThreads(8)
W, H = 3840, 2160


def crop_mask(f=1489):
    raw = painted(f)
    # The first assembly frame is a clean plate almost everywhere. Difference in
    # both chroma and luma isolates the shell, cables and antenna.
    plate = cv.resize(master[0], (960, 540), interpolation=cv.INTER_AREA)
    plate = cv.medianBlur(plate, 19)
    plate = cv.GaussianBlur(plate, (15, 15), 4)
    diff = cv.absdiff(raw, cv.resize(plate, (W, H), interpolation=cv.INTER_CUBIC))
    b, g, r = cv.split(raw)
    err = diff.max(2)
    mask = (err > 13).astype("uint8")
    mask[(b.astype("int16") - r > 13) & (b > g) & (err < 29)] = 0
    mask[0:840, :1350] = 0
    mask[:, 2700:] = 0
    mask[:1380, :1160] = 0
    mask[:1810, :790] = 0
    mask[0:170, :] = 0
    mask[0:477, 1460:] = 0
    n, l, s, cent = cv.connectedComponentsWithStats(mask, 8)
    mask = (np.isin(l, np.nonzero((s[:, 4] > 500) & (s[:, 4] < 5000000))[0])).astype("uint8")
    mask = cv.morphologyEx(mask, cv.MORPH_CLOSE, cv.getStructuringElement(cv.MORPH_ELLIPSE, (9, 9)))
    # Preserve openings between the braided wires.
    n, l, s, cent = cv.connectedComponentsWithStats(1 - mask, 8)
    mask[np.isin(l, np.nonzero(s[:, 4] < 4100)[0])] = 1
    from scipy.interpolate import PchipInterpolator

    xs, ys = zip(
        *[
            (1481, 870),
            (1500, 784),
            (1527, 711),
            (1562, 641),
            (1608, 575),
            (1658, 529),
            (1713, 503),
            (1779, 488),
            (1848, 481),
            (1917, 486),
            (1990, 496),
            (2049, 509),
            (2110, 526),
        ]
    )
    for xt, yt in zip(
        range(1481, 2111), PchipInterpolator(xs, ys)(np.arange(1481, 2111)).round().astype(int)
    ):
        mask[460:895, xt] = 0
        mask[yt:895, xt] = 1
    mask = cv.GaussianBlur(cv.erode(mask * 255, np.ones((3, 3), np.uint8)), (7, 7), 1.52)
    mask[2130:, 800:2200] = 255
    imsave("output/key.png", mask)
    print("silhouette", cv.boundingRect(mask))
    return raw, mask


def layer(f=1489):
    raw, mask = crop_mask(f)
    # A cool rim on the 3/4 portrait and a narrow amber rim inside the disk.
    y, x = np.ogrid[:H, :W]
    m = mask.astype("float32") / 255

    def soft(m, k):
        small = cv.resize(m, (W // k, H // k), interpolation=cv.INTER_AREA)
        return cv.resize(cv.GaussianBlur(small, (0, 0), 4.6), (W, H), interpolation=cv.INTER_LINEAR)

    rim = np.maximum(0, m - soft(m, 4)) * 0.76 + np.maximum(0, m - soft(m, 14)) * 0.32
    rim *= (0.12 + 0.88 * np.clip((y - 300) / 440, 0, 1)).astype("float32")
    mat = raw.astype("float32")
    mat = mat + (mat - cv.GaussianBlur(mat, (0, 0), 5)) * 0.20
    sun = np.clip((x - 1110) / 680, 0, 1).astype("float32")
    for i, (a, b) in enumerate([(208, 52), (155, 125), (109, 248)]):
        mat[:, :, i] += rim * (a + (b - a) * sun)
    fade = np.clip((y / H - 0.798) / 0.2, 0, 1) ** 1.2
    mat = mat * (1 - 0.53 * fade[:, :, None])
    arr = np.dstack((np.clip(mat, 0, 255).astype("uint8"), mask))
    imsave("output/subject.png", arr)
    return arr


def field(shape, seed, scales):
    rng = np.random.default_rng(seed)
    h, w = shape
    a = np.zeros((h, w), np.float32)
    for s, k in scales:
        sm = rng.normal(size=(max(2, int(h / s)), max(2, int(w / s)))).astype("float32")
        a += cv.resize(sm, (w, h), interpolation=cv.INTER_CUBIC) * k
    return a


def background():
    rng = np.random.default_rng(78)
    w, h = 4224, 2448
    cy = 1214
    cx = 2862
    x = np.arange(w, dtype="float32")[None, :] - cx
    y = np.arange(h, dtype="float32")[:, None] - cy
    rr = np.sqrt(x * x + y * y)
    dist = rr - 980
    noise = field(
        (h, w),
        782,
        [
            (690, 0.095),
            (335, 0.08),
            (152, 0.062),
            (68, 0.041),
            (28, 0.023),
            (11, 0.012),
            (6, 0.008),
        ],
    )
    noise2 = field(
        (h, w), 2711, [(312, 0.51), (113, 0.23), (66, 0.10), (12, 0.07), (5, 0.039), (2, 0.018)]
    )
    cloud = np.maximum(0, 1 + noise * 2.33)
    cool = np.exp(-((x + 435) ** 2 + (y + 370) ** 2) / 1950000) * cloud
    sky = np.dstack((12 + 76 * cool, 11 + 59 * cool, 7 + 41 * cool)).astype("float32")
    # Gigantic eclipsed sun, glow and scattering
    sun = np.clip((1 - dist) * 0.67, 0, 1)
    tone = np.clip(0.7 - y / 2100 + noise - 0.191 * (rr / 1700), 0.08, 1)
    corona = (
        np.exp(-abs(dist) * 0.0035) * 0.54
        + np.exp(-abs(dist) * 0.018) * 0.37
        + np.exp(-abs(dist) * 0.092) * 0.63
    ) * (1 + noise2 * 0.14)
    ta = np.arctan2(y, x)
    corona *= np.clip(0.74 - 0.42 * np.sin(ta + 0.22), 0.25, 1.1)
    for j, (a, b, c) in enumerate([(0, 63, 54), (12, 136, 102), (53, 232, 196)]):
        sky[:, :, j] = sky[:, :, j] * (1 - sun) + sun * (a + b * tone) + corona * c
        sky[:, :, j] += (5, 20, 36)[j] * np.exp(-np.abs(dist - 36) / 1.6)
        sky[:, :, j] += (106, 121, 95)[j] * np.exp(-np.abs(dist + 2) / 6)
    # Atmosphere below the skyline
    dark = np.clip((y + 50) / 1370, 0, 1) ** 1.42
    sky = sky * (1 - 0.91 * dark[:, :, None])
    # faint anamorphic key
    softbeam = np.exp(-((x - 440) ** 2 / 800000 + (y + 140) ** 2 / 16700))
    sky += softbeam[:, :, None] * np.array([8, 26, 58], np.float32)
    sky += rng.normal(0, 1.37, (h, w, 1)).astype("float32")
    # Backlit sparks
    for j in range(1082):
        xx, yy = rng.integers(0, w), rng.integers(0, h)
        if xx < 1830 and yy < 1560 and rng.random() > 0.15:
            continue
        f = float(rng.uniform(0.16, 0.81)) * (0.58 if xx < 1800 else 1.0)
        color = (np.array([115, 196, 255]) * f).tolist()
        cv.line(
            sky,
            (xx, yy),
            (xx + int(rng.integers(0, 6)), yy - int(rng.integers(2, 9))),
            color,
            int(rng.choice([1, 1, 2, 2, 3])),
            cv.LINE_AA,
        )
    a = np.clip(sky, 0, 255).astype("uint8")
    imsave("output/sky.png", a)
    return a


@lru_cache(None)
def font(n, size, w=0):
    f = ImageFont.truetype(str(Path(os.environ.get("ANDROID_FONTS", "../fonts")) / n), size)
    if w:
        f.set_variation_by_axes([w])
    return f


def ink(txt, sz, clr, weight=900, fname="NotoSansSC-VF.ttf", track=0, slant=0, fracture=False):
    f = font(fname, sz, weight)
    bbox = f.getbbox(txt)
    a = Image.new("L", (round(f.getlength(txt) + len(txt) * max(track, 0) + sz * 0.6), int(sz * 2)))
    d = ImageDraw.Draw(a)
    x = sz * 0.12
    for c in txt:
        d.text((x, sz * 0.03), c, font=f, fill=255)
        x += f.getlength(c) + track
    a = a.crop(a.getbbox())
    t = np.asarray(a)
    h, w = t.shape
    if slant:
        t = cv.warpAffine(
            t,
            np.array([[1.0, -slant, slant * h], [0.0, 1.0, 0.0]]),
            (round(w + slant * h + 2), h),
            flags=cv.INTER_CUBIC,
        )
    if fracture:
        t = t.copy()
        for pos in [(0.05, 0.776), (0.772, 0.20), (0.915, 0.871)]:
            px, py = int(t.shape[1] * pos[0]), int(h * pos[1])
            r = round(h * 0.18)
            cv.line(
                t,
                (px - r, py + r // 2),
                (px + r, py - r // 2),
                0,
                max(2, round(h * 0.012)),
                cv.LINE_AA,
            )
    h, w = t.shape
    top, btm = clr
    g = np.linspace(top, btm, h, dtype="float32")[:, None, :]
    rgb = np.empty((h, w, 3), np.float32)
    rgb[:] = g
    if fracture:
        rgb += np.random.default_rng(62).normal(0, 4, (h, w, 1)).astype("float32")
        rgb[:3] += 28
        rgb[-5:] *= 0.67
    return Image.fromarray(np.dstack((np.clip(rgb, 0, 255).astype("uint8"), t)))


iv = ((255, 253, 237), (221, 222, 211))
orange = ((255, 153, 59), (236, 73, 13))
cream = ((255, 247, 221),) * 2


def sized(img, w=None, h=None):
    if w is None:
        w = round(img.width * h / img.height)
    if h is None:
        h = round(img.height * w / img.width)
    return img.resize((int(w), int(h)), Image.Resampling.LANCZOS)


def lockup():
    a = Image.new("RGBA", (780, 174))
    mark = sized(Image.open("whale.png"), h=158)
    a.alpha_composite(mark, (0, 6))
    ImageDraw.Draw(a).line((138, 33, 138, 139), fill=(255, 250, 229, 155), width=3)
    name = ink("好白一只鲸", 93, cream, 680, track=9)
    a.alpha_composite(name, (188, (174 - name.height) // 2))
    return a.crop(a.getbbox())


def lettering():
    top = ink("机械", 594, iv, 950, track=-23, slant=0.122, fracture=True)
    bottom = ink("觉醒", 594, orange, 950, track=-21, slant=0.122, fracture=True)
    title1 = sized(top, 1362, 556)
    title2 = sized(bottom, 1362, 556)
    logo = sized(lockup(), 609)
    caption = sized(ink("GPT-6.3 Astra", 125, cream, 0, "arialbd.ttf", track=1), 743)
    cap2 = sized(ink("Blender", 125, cream, 0, "arialbd.ttf", track=1), 438)
    line = Image.new("RGBA", (1364, 127))
    line.alpha_composite(caption, (0, (127 - caption.height) // 2))
    line.alpha_composite(cap2, (918, (127 - cap2.height) // 2))
    d = ImageDraw.Draw(line)
    for z in [-1, 1]:
        d.line((830 + z * 31, 63 - 31, 830 - z * 31, 63 + 31), (255, 116, 49), width=13)
    return [(logo, 226, 142), (title1, 228, 452), (title2, 155, 1051), (line, 190, 1781)]


def prep():
    subject = layer()
    sky = background()
    return sky, subject


def compose(sky, sub, sl, scale=1.305, motion=0.0, fade=1.0, moving=False, aspect=False):
    # x = 1930 centre of skull, y = 1150 at the pivot
    center = (2652 + motion * 44, 1118 + motion * 6) if not aspect else (2569, 1118)
    offset = np.float32(
        [[scale, 0, center[0] - scale * 1930], [0, scale, center[1] - scale * 1150]]
    )
    bg = cv.warpAffine(
        sky,
        np.float32([[1, 0, -192 - motion * 36 - 49 * int(aspect)], [0, 1, -144 - motion * 21]]),
        (W, H),
        flags=cv.INTER_LINEAR,
    )
    if aspect:
        k = np.clip((np.arange(3840, dtype="float32") - 1290) / 829, 0, 1)
        bg = (bg * (0.45 + 0.55 * (k * k * (3 - 2 * k)))[None, :, None]).astype("uint8")
    subj = cv.warpAffine(sub, offset, (W, H), flags=cv.INTER_CUBIC)
    fg = cv.cvtColor(subj, cv.COLOR_BGRA2BGR)
    alpha = subj[:, :, 3]
    img = cv.blendLinear(fg, bg, alpha.astype("float32"), (255 - alpha).astype("float32"))
    # hand-set title
    im = Image.fromarray(cv.cvtColor(img, cv.COLOR_BGR2RGB))
    for ix, (layer, x, y) in enumerate(sl):
        if moving:
            ph = np.clip((fade - 0.092 * ix) * 1.5, 0, 1)
            alpha = 1 - (1 - ph) ** 3
            off = round((1 - alpha) * 141)
            if alpha == 0:
                continue
            x -= off
            if alpha < 1:
                layer = layer.copy()
                layer.putalpha(layer.getchannel("A").point(lambda i: round(i * alpha)))
        if aspect:
            x = round(x * 0.79 + 448)
            layer = sized(layer, round(layer.width * 0.777))
            if ix == 2:
                y -= 96
            if ix == 3:
                y -= 185
        im.paste(layer, (x, y), layer)
    return cv.cvtColor(np.asarray(im), cv.COLOR_RGB2BGR)


if __name__ == "__main__":
    sky, sub = prep()
    sl = lettering()
    for j, (a, x, y) in enumerate(sl):
        a.save("output/layer%d.png" % j)
    im = compose(sky, sub, sl)
    imsave(out / "机械觉醒_横版封面.jpg", im, 98)
    imsave(out / "机械觉醒_4比3封面.jpg", compose(sky, sub, sl, 1.23, aspect=True)[:, 480:3360], 98)
    imsave("qa/poster_check.jpg", cv.resize(im, (640, 360), interpolation=cv.INTER_AREA), 93)
