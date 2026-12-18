from assets import *
from PIL import Image, ImageFilter
from math import exp, pi, sin

cv.setNumThreads(6)
W, H = 3840, 2160


def curve(t):
    t = min(1.0, max(float(t), 0.0))
    return t * t * (3 - 2 * t)


def positions():
    with np.load(parent / "track/helmet.npz") as tr:
        return np.asarray(
            [
                (tr[str(i)][:2, 2] - 0.091 * tr[str(i)][:2, 0] - 0.041 * tr[str(i)][:2, 1]) * 2
                for i in range(1470, 1494)
            ]
        )


def assemble():
    return np.memmap(tmp / "regen/output/uhd.raw", mode="r", dtype="uint8", shape=(47, H, W, 3))


def opening_frames():
    # Extract the same moving helmet take from the previous approved-body master, before any title work.
    p = subprocess.Popen(
        [
            ff,
            "-nostdin",
            "-xerror",
            "-v",
            "error",
            "-ss",
            "61.25",
            "-i",
            str(oldver("4K")),
            "-map",
            "0:v:0",
            "-frames:v",
            "24",
            "-an",
            "-vf",
            "scale=in_color_matrix=bt709:in_range=tv:out_range=pc:flags=bicubic+accurate_rnd+full_chroma_int",
            "-pix_fmt",
            "bgr24",
            "-f",
            "rawvideo",
            "pipe:1",
        ],
        stdout=subprocess.PIPE,
    )
    try:
        for i in range(24):
            a = np.frombuffer(p.stdout.read(W * H * 3), np.uint8).reshape(H, W, 3)
            yield a
        assert p.wait() == 0
    finally:
        p.stdout.close()
        if p.poll() is None:
            p.kill()


def moving(i, pic, pts):
    t = i / 24
    v = curve(t)
    z = 1.507 - 0.19 * t - 0.045 * curve((i - 15) / 10)
    x = 2100 + 280 * v
    y = 1082 - 387 * v
    # Keep the visor and the orange crown in the same quadrant throughout the dolly.
    xx, yy = pts[i]
    dx = x - xx * z
    dy = y - yy * z
    assert max(dx, dy) <= 0 and dy + H * z >= H and dx + W * z >= W, (i, dx, dy)
    return cv.warpAffine(pic, np.float32([[z, 0, dx], [0, z, dy]]), (W, H), flags=cv.INTER_CUBIC)


def matte():
    photo = grab(dest / (title + "_16比9.jpg"))
    layerroot = proj / "海报设计/排版/16比9"
    back = (
        Image.open(layerroot / "机身印花底图.png")
        .convert("RGB")
        .resize((W, H), Image.Resampling.LANCZOS)
        .filter(ImageFilter.UnsharpMask(1.25, 19, 4))
    )
    base = cv.cvtColor(np.asarray(back), cv.COLOR_RGB2BGR)
    t = Image.open(layerroot / "01_横版_标题.png").convert("RGBA")
    mark = Image.open(layerroot / "频道署名.png").convert("RGBA")
    tiles = []
    for layer, bbox, first, last in [
        (t, (120, 309, 733, 502), 23, 31),
        (t, (120, 573, 1163, 762), 24, 32),
        (t, (120, 801, 1163, 1052), 24, 34),
        (t, (120, 1120, 1163, 1209), 28, 38),
        (mark, (120, 1509, 547, 1627), 25, 36),
    ]:
        x, y, r, b = [round(n * 1.25) for n in bbox]
        tile = layer.crop(bbox).resize((r - x, b - y), Image.Resampling.LANCZOS)
        a = np.array(tile)
        tiles.append(
            (
                x,
                y,
                a[:, :, 2::-1].astype("float32"),
                a[
                    :,
                    :,
                    3:,
                ].astype("float32")
                / 255,
                first,
                last,
            )
        )
    return photo, base, tiles


def lettering(i, frame, pieces):
    for x, y, bgr, a, st, en in pieces:
        if i <= st:
            continue
        k = min(1, (i - st) / (en - st))
        motion = 1 - (1 - k) ** 3
        tx = x - int(round(64 * (1 - motion)))
        ty = y + int(round(13 * (1 - motion)))
        h, w = a.shape[:2]
        patch = frame[ty : ty + h, tx : tx + w]
        alpha = curve(min(1, k * 1.5)) * a
        patch[:] = np.clip(patch + (bgr - patch) * alpha + 0.5, 0, 255).astype("uint8")
    return frame


def plane(i, base):
    # Pull back to the full, locked still. No mesh deformation or replacement of illustrated components.
    t = min(1, (i - 24) / 18)
    q = (1 - t) ** 3
    z = 1 + 0.065 * q
    dx = (1 - z) * 3000
    dy = (1 - z) * 424
    return cv.warpAffine(base, np.float32([[z, 0, dx], [0, z, dy]]), (W, H), flags=cv.INTER_CUBIC)


def sheen_data(pic):
    x0 = 1470
    a = pic[:, x0:]
    g = cv.cvtColor(a, cv.COLOR_BGR2GRAY).astype("float32")
    # Isolate existing high-frequency metallic surfaces and the wire cage. Exclude the background.
    hi = np.maximum(0, g - cv.GaussianBlur(g, (0, 0), 6))
    spec = np.clip((g - 66) / 124, 0, 1) * np.clip(hi * 0.022, 0, 1)
    spec = cv.GaussianBlur(spec, (0, 0), 1.2)
    spec = (
        0.64 * spec
        + 0.34 * cv.GaussianBlur(spec, (0, 0), 5)
        + 0.23 * cv.GaussianBlur(spec, (0, 0), 16)
    )
    v, u = np.mgrid[:H, : a.shape[1]].astype(np.float32)
    spec *= np.clip(u / 95, 0, 1)
    return spec, u + 0.55 * v


def sheen(i, pic, material):
    if not (42 <= i < 86):
        return pic
    t = (i - 42) / 44
    ref = pic[:, 1470:]
    l, coord = material
    main = 430 + t * 2240
    light = (
        86
        * l
        * np.exp(-(((coord - main) / 243) ** 2))
        * min(1.0, curve(t * 8) * curve((1 - t) * 8))
    )
    out = ref.astype("float32")
    out = out + light[:, :, None] * np.array([1.0, 0.94, 0.83], np.float32) * (1.0 - out / 302.0)
    ref[:] = np.clip(out + 0.5, 0, 255).astype(np.uint8)
    return pic


def streak(i, pic):
    # The optical glint is centered on the original mechanical lock sound at 1.000s.
    if not 20 <= i <= 28:
        return pic
    phase = (i - 20) / 8
    xs = np.arange(W, dtype="float32")
    shift = 3620.0 - 4140 * phase
    w = sin(pi * phase) ** 2
    bump = (
        np.exp(-(((xs - shift) / 763) ** 2)) * 0.52 + np.exp(-(((xs - shift) / 1780) ** 2)) * 0.16
    ) * w
    halo = bump[None, :, None] * np.array([46, 94, 142], np.float32)
    return cv.add(pic, cv.repeat(halo.astype("uint8"), H, 1))


def release(i, pic, b):
    # Defocus into the original wire drawing shot. The first assembly frame remains at its original PTS.
    p = curve((i - 85) / 12)
    if p <= 0:
        return pic
    z = 1 + 0.095 * p
    px = 1780
    py = 1210
    v = cv.warpAffine(
        pic, np.float32([[z, 0, px * (1 - z)], [0, z, py * (1 - z)]]), (W, H), flags=cv.INTER_CUBIC
    )
    small = cv.resize(v, (960, 540), interpolation=cv.INTER_AREA)
    soft = cv.resize(
        cv.GaussianBlur(small, (0, 0), 0.1 + 15 * p), (W, H), interpolation=cv.INTER_LINEAR
    )
    a = cv.addWeighted(v, 1 - curve(p * 1.65), soft, curve(p * 1.65), 0)
    k = curve((i - 86) / 11)
    return cv.addWeighted(a, 1 - k, b, k, 0)


def make():
    raw = assemble()
    pic, base, layers = matte()
    pts = positions()
    finish = sheen_data(pic)
    for i, src in enumerate(opening_frames()):
        yield streak(i, moving(i, src, pts))
    for i in range(24, 97):
        if i < 42:
            a = plane(i, base)
            a = lettering(i, a, layers)
            if i >= 39:
                a = cv.addWeighted(a, (42 - i) / 4, pic, 1 - (42 - i) / 4, 0)
            a = streak(i, a)
        else:
            a = sheen(i, pic.copy(), finish)
            if i > 85:
                a = release(i, a, raw[0])
        yield a
    for i in range(47):
        yield raw[i]


def render():
    t = time.time()
    records = []
    with open(tmp / "opening.bgr", "wb") as f:
        for i, frame in enumerate(make()):
            f.write(memoryview(frame))
            small = cv.resize(frame, (480, 270), interpolation=cv.INTER_AREA)
            records.append(small)
            if i % 24 == 0:
                print("opening", i, round(time.time() - t, 2), flush=True)
    assert len(records) == 144
    np.save(tmp / "before.npy", records)
    assert (tmp / "opening.bgr").stat().st_size == 144 * W * H * 3


if __name__ == "__main__":
    render()
