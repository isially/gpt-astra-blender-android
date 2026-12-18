from poster import *


def ease(s):
    s = max(0, min(s, 1))
    return s * s * (3 - 2 * s)


def move(i):
    # Match the last live portrait to the cutout on original frame 1489.
    if i < 24:
        t = i / 24
        a = painted(1465 + i)
        p = head[1465 + i][:2, 2] * 2
        final = head[1489][:2, 2] * 2
        zoom = 2.04 - (2.04 - 1.418) * (1 - (1 - t) ** 1.36)
        x = 2018 + (2652 + 44 + 1.418 * (final[0] - 1930) - 2018) * ease(t)
        y = 990 + (1118 + 6 + 1.418 * (final[1] - 1150) - 990) * ease(t)
        return cv.warpAffine(
            a,
            np.float32([[zoom, 0, x - zoom * p[0]], [0, zoom, y - zoom * p[1]]]),
            (W, H),
            flags=cv.INTER_CUBIC,
            borderMode=cv.BORDER_REPLICATE,
        )
    t = (i - 24) / 72
    m = (1 - t) ** 2.6 - 0.22 * t
    return compose(sky, sub, sl, 1.30 + 0.118 * m, m, (i - 24) / 16, True)


def particles(i):
    # A few short, deliberately soft trails for the title.
    small = np.zeros((1080, 1920, 3), np.uint8)
    for x, y, s, u, d, f in embers:
        x = x + i * s * u
        y = y - i * s
        if x < 0 or x > 1918 or y < 0 or y > 1079:
            continue
        g = (0.45 + 0.54 * math.sin(f + i * 0.088)) * (0.38 if x < 820 and y < 840 else 1)
        if g <= 0.03:
            continue
        cv.line(
            small,
            (int(x), int(y)),
            (int(x + s * u * 0.7), int(y - s * 1.32)),
            (g * 50, g * 147, g * 232),
            d,
            cv.LINE_AA,
        )
    small = cv.GaussianBlur(small, (7, 7), 1.25)
    return cv.resize(small, (W, H))


def build(i):
    a = move(i)
    if 16 <= i <= 33:
        # Bright, warm edge crosses the matched cut.
        t = (i - 16) / 17
        px = int(3840 - 3710 * t)
        beam = (
            np.exp(-(((np.arange(W, dtype="float32") - px) / 669) ** 2)) * 0.90 + 0.09
        ) * math.sin(pi * t) ** 2
        flare = beam[None, :, None] * np.array([62, 133, 208], np.float32)
        a = cv.add(a, cv.repeat(flare.astype("uint8"), H, 1))
    if i >= 22:
        a = cv.add(a, particles(i))
    if i >= 89:
        k = ease((i - 89) / 8)
        b = cv.resize(a, (960, 540), interpolation=cv.INTER_AREA)
        b = cv.resize(cv.GaussianBlur(b, (0, 0), 0.25 + 15 * k), (W, H))
        a = cv.addWeighted(a, 1 - k, b, k, 0)
        a = cv.addWeighted(a, 1 - k, master[0], k, 0)
    return a


if __name__ == "__main__":
    rng = np.random.default_rng(143)
    embers = [
        (x, y, s, u, int(d), p)
        for x, y, s, u, d, p in zip(
            rng.uniform(-80, 1920, 232),
            rng.uniform(0, 1440, 232),
            rng.uniform(0.29, 3.92, 232),
            rng.uniform(0.03, 0.56, 232),
            rng.choice([1, 2, 3, 5], 232, p=[0.3, 0.43, 0.24, 0.03]),
            rng.uniform(0, 8, 232),
        )
    ]
    sky = cv.imread("output/sky.png")
    sub = cv.imread("output/subject.png", -1)
    sl = lettering()
    with open("output/intro.raw", "wb") as f:
        for i in range(97):
            a = build(i)
            f.write(memoryview(a))
            if i % 20 == 0:
                print("Intro", i, flush=True)
    print("Intro finished")
