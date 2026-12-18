from base import *

cv.setNumThreads(5)


def load_track(s):
    return {int(k): v for k, v in np.load("track/" + s + ".npz").items()}


head = load_track("helmet")
torso = load_track("chest")
if Path("track/torso_final.npz").exists():
    torso.update(load_track("torso_final"))
# The hand obscures the tracked region for several frames at 31.5 s.
# Interpolate the unoccluded plate motion, then stencil the hand back over it.
from scipy.interpolate import PchipInterpolator

anchor = [748, 750, 751, 752, 763, 764, 766, 768]
curve = PchipInterpolator(anchor, np.stack([torso[k] for k in anchor]))
for k in range(753, 763):
    torso[k] = curve(k)
for k in range(750, 765):
    torso[k][0, 1] = np.interp(k, [749, 755, 765], [-18, 1, 24])
for k in [774, 775, 1030, 1031]:
    torso[k] = torso[k - 1] * 2 - torso[k - 2]
for k in [818, 817, 1156]:
    torso[k] = torso[k + 1] * 2 - torso[k + 2]
master = np.memmap("output/uhd.raw", mode="r", dtype="uint8", shape=(1706, 2160, 3840, 3))
whale = cv.imread("whale.png", cv.IMREAD_UNCHANGED)[:, :, 3]
# Mipmaps antialias the paint through the camera move.
mips = {
    n: cv.resize(whale, (round(n * 751 / 1291), n), interpolation=cv.INTER_AREA)
    for n in (32, 48, 64, 90, 128, 180, 256, 360, 512, 768, 1024)
}


def lin(f, pairs):
    return np.interp(f, *zip(*pairs))


def brand(a, i, m, helmet=False):
    p = m.copy()
    u, v = p[:2, 0], p[:2, 1]
    h = np.linalg.norm(v)
    w = np.linalg.norm(u)
    if helmet:
        u *= lin(i, [(1441, 1), (1573, 0.95), (1614, 0.98), (1630, 0.824), (1776, 0.824)])
        v *= lin(i, [(1441, 1), (1565, 0.98), (1655, 1.02)])
        p[:2, 2] += u * (-0.091) + v * (-0.041)
        p[:2, :2] *= 1.058
        opacity = lin(i, [(1440, 0), (1444, 0.04), (1450, 1), (1771, 1), (1777, 0.06)])
    else:
        if 892 <= i <= 955:
            factor = lin(i, [(895, 0.52), (906, 0.68), (917, 0.85), (935, 1.02), (949, 1.0)])
            blend = lin(i, [(892, 0), (899, 1), (945, 1), (955, 0)])
            v[:] = v * (1 - blend) + blend * np.array(
                [lin(i, [(899, 0.53), (933, 0.39), (948, 0.35)]), 0.943]
            ) * w / max(0.53, factor)
            p[:2, 2] += np.array([1, -0.1]) * lin(i, [(899, 0), (918, 19), (934, 11), (949, 0)])
        if 572 <= i < 725 or 725 <= i < 746:
            p[:2, 2] += np.array([1, 0.84]) * lin(
                i, [(572, 2), (580, 19), (587, 8), (724, 4), (737, 46), (746, 0)]
            )
        p[:2, :2] *= 0.82 if i < 1200 else 0.76
        opacity = lin(
            i,
            [
                (550, 0),
                (554, 1),
                (574, 1),
                (584, 0),
                (725, 0),
                (737, 0.63),
                (745, 1),
                (858, 1),
                (867, 0),
                (892, 0),
                (900, 1),
                (1186, 1),
                (1192, 0),
                (1492, 1),
                (1771, 1),
                (1776, 0),
            ],
        )
    if opacity <= 0:
        return
    p[:2] *= 2
    x, y = p[:2, 2]
    length = np.linalg.norm(p[:2, 1])
    r = round(max(np.linalg.norm(p[:2, 0]), length) * 0.86) + 10
    x0, y0 = max(0, round(x) - r), max(0, round(y) - r)
    x1, y1 = min(3840, round(x) + r), min(2160, round(y) + r)
    if x0 >= x1 or y0 >= y1:
        return
    patch = a[y0:y1, x0:x1]
    mark = mips[min(mips, key=lambda k: abs(k - length * 1.16))]
    mh, mw = mark.shape
    trans = p @ np.array([[1 / mh, 0, -mw / mh * 0.5], [0, 1 / mh, -0.5], [0, 0, 1]])
    trans[:2, 2] -= (x0, y0)
    mask = cv.warpAffine(mark, trans[:2], (x1 - x0, y1 - y0), flags=cv.INTER_LINEAR)
    mask = cv.GaussianBlur(mask, (5, 5), 0.94 if length > 185 else 0.85).astype("float32") / 255
    value = patch.astype("float32")
    b, g, r = cv.split(value)
    warm = np.clip((r - b - 14) / 44, 0, 1)
    if not helmet:
        # Orange key removes any foreground links, fingers and wire cages.
        warm *= np.clip((r - g - 9) / 28, 0, 1)
        warm = cv.GaussianBlur(cv.erode(warm, np.ones((3, 3), np.uint8)), (3, 3), 0.7)
    else:
        warm = 0.80 + 0.20 * warm
    detail = g - cv.GaussianBlur(g, (9, 9), 2.66)
    wear = np.clip(1 - np.maximum(np.abs(detail) - 20, 0) * 0.013, 0.42, 1)
    mask *= warm * wear * opacity
    gloss = np.clip((g - 107) * 0.298 + (b - 50) * 0.19, 0, 83)
    ink = (
        np.stack([b * 0.095 + 24, g * 0.063 + 19, r * 0.045 + 11], axis=-1)
        + (gloss + detail * 0.34)[:, :, None]
    )
    if 1550 <= i <= 1587:
        ink += max(0, 1 - abs(i - 1568) / 17) * np.array([23, 39, 58], dtype="float32")
    patch[:] = np.clip(value + (ink - value) * mask[:, :, None] * 0.977, 0, 255).astype("uint8")


def painted(i):
    a = master[i - 97].copy()
    if i in head:
        brand(a, i, head[i], True)
    if i in torso:
        brand(a, i, torso[i])
    return a


if __name__ == "__main__":
    data = []
    for n in [
        554,
        564,
        568,
        575,
        737,
        745,
        752,
        758,
        764,
        769,
        824,
        831,
        839,
        846,
        856,
        904,
        918,
        925,
        937,
        949,
        965,
        973,
        989,
        1178,
        1452,
        1468,
        1486,
        1503,
        1516,
        1569,
        1600,
        1620,
        1653,
        1678,
        1692,
        1730,
    ]:
        a = painted(n)
        if n in [564, 764, 831, 846, 973, 1486, 1490, 1503, 1653, 1678]:
            imsave("qa/color%d.jpg" % n, cv.resize(a, (1152, 648), interpolation=cv.INTER_AREA), 96)
        p = (head if n > 1400 else torso)[n]
        x, y = p[:2, 2] * 2
        s = np.linalg.norm(p[:2, 1]) * 2
        r = 205 / (s * 2.1)
        data.append(
            (n, cv.warpAffine(a, np.array([[r, 0, 102 - x * r], [0, r, 102 - y * r]]), (205, 205)))
        )
    sheet(data, 6, 205, "qa/lock.jpg")
