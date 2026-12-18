"""以原片和交付片抽查已知轨迹上的鲸标图案，无需中间帧。CSV 中用相对暗化和图案相关性定位遮挡或强光。"""

from pathlib import Path
import cv2 as cv, numpy as np, csv, os

os.chdir(Path(__file__).resolve().parent)
from scipy.interpolate import PchipInterpolator

cv.setNumThreads(4)


def load(name):
    with np.load("track/" + name + ".npz") as z:
        return {int(k): v for k, v in z.items()}


head = load("helmet")
chest = load("chest")
chest.update(load("torso_final"))
anchors = [748, 750, 751, 752, 763, 764, 766, 768]
curve = PchipInterpolator(anchors, np.stack([chest[k] for k in anchors]))
for i in range(753, 763):
    chest[i] = curve(i)
for i in range(750, 765):
    chest[i][0, 1] = np.interp(i, [749, 755, 765], [-18, 1, 24])
whale = cv.imread("whale.png", -1)[:, :, 3]
mask = cv.resize(whale, (116, 200), interpolation=cv.INTER_AREA)
mark = mask > 218
rim = (cv.dilate(mask, np.ones((17, 17), np.uint8)) > 210) & (mask < 10)


def crop(a, i, part):
    p = (head if part == "头盔" else chest)[i].copy()
    if part == "头盔":
        p[:2, 0] *= np.interp(i, [1441, 1573, 1614, 1630, 1776], [1, 0.95, 0.98, 0.824, 0.824])
        p[:2, 1] *= np.interp(i, [1441, 1565, 1655], [1, 0.98, 1.02])
        p[:2, 2] -= p[:2, 0] * 0.091 + p[:2, 1] * 0.041
        p[:2, :2] *= 1.058
    else:
        p[:2, :2] *= 0.82 if i < 1200 else 0.76
    p = p[:2] @ np.array([[0.005, 0, -0.29], [0, 0.005, -0.5], [0, 0, 1.0]])
    return cv.warpAffine(
        a, p * (a.shape[1] / 1920), (116, 200), flags=cv.WARP_INVERSE_MAP | cv.INTER_LINEAR
    )


ns = {
    "胸甲": [
        554,
        564,
        568,
        747,
        *range(750, 768),
        769,
        824,
        831,
        839,
        846,
        856,
        965,
        973,
        989,
        1178,
        1503,
        1516,
        1569,
        1600,
        1620,
        1653,
        1678,
        1692,
        1730,
    ],
    "头盔": [1452, 1468, 1486, 1489, 1503, 1516, 1569, 1600, 1620, 1653, 1678, 1692, 1730, 1758],
}
samples = sorted({i for items in ns.values() for i in items})


def extract(file):
    cap = cv.VideoCapture(str(file.resolve()))
    assert cap.isOpened()
    res = {}
    last = -1
    for i in samples:
        if i - last > 110:
            assert cap.set(cv.CAP_PROP_POS_FRAMES, i)
        else:
            for _ in range(i - last - 1):
                assert cap.grab()
        ok, a = cap.read()
        assert ok and round(cap.get(cv.CAP_PROP_POS_FRAMES)) == i + 1
        for part, nums in ns.items():
            if i in nums:
                res[i, part] = crop(a, i, part)
        last = i
    cap.release()
    return res


src = extract(next(Path("..").glob("OpenAI*.mp4")))
with open("qa/鲸标抽查.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(
        [
            "版本",
            "位置",
            "帧号",
            "秒",
            "图案内原片暖色占比",
            "标内相对邻域暗化值",
            "标内非暖色区亮度变化中位数",
            "暗化图与标志形状相关系数",
        ]
    )
    for quality in ["1080p", "4K"]:
        vid = extract(next(Path("../交付").glob("*_" + quality + ".mp4")))
        for i, part in sorted(src):
            b, g, r = cv.split(src[i, part].astype(float))
            warm = (r - b > 34) & (r - g > 22)
            diff = cv.cvtColor(src[i, part], cv.COLOR_BGR2GRAY).astype(float) - cv.cvtColor(
                vid[i, part], cv.COLOR_BGR2GRAY
            )
            signal = np.median(diff[mark]) - np.median(diff[rim])
            other = np.median(diff[mark & ~warm]) if (mark & ~warm).sum() > 40 else None
            cor = np.corrcoef(np.clip(diff, -22, 140).ravel(), mask.ravel())[0, 1]
            record = [
                quality,
                part,
                i,
                round(i / 24, 4),
                round(warm[mark].mean(), 3),
                round(signal, 1),
                round(other, 1) if other is not None else "",
                round(cor, 3),
            ]
            w.writerow(record)
            if quality == "1080p" or cor < 0.45:
                print(*record)
