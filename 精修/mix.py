from base import *
from scipy.io import wavfile
from scipy import signal
from scipy.ndimage import maximum_filter1d, gaussian_filter1d

sr, src = wavfile.read("src/reference.wav")
N = 1803 * 2000
assert sr == 48000 and len(src) >= N
src = src[:N].astype("float32")
music = signal.sosfilt(signal.butter(2, 27, "highpass", fs=sr, output="sos"), src, axis=0).astype(
    "float32"
)
music *= np.interp(
    np.arange(N) / 2000,
    [0, 57, 76, 84, 97, 118, 145, 220, 288, 365, 1803],
    [0.57, 0.57, 0.48, 0.65, 0.96, 1.08, 1.11, 1.12, 1.09, 0.97, 0.97],
)[:, None].astype("float32")
rng = np.random.default_rng(489)
aux = np.zeros((N, 2), dtype="float32")
tally = []


def par(n):
    return np.arange(round(sr * n)) / sr


def band(t, f1, f2):
    ns = signal.sosfilt(
        signal.butter(2, [f1, f2], "bandpass", fs=sr, output="sos"), rng.normal(size=len(t))
    )
    return ns / (np.std(ns) + 0.0001)


def put(sec, sig, pan=0):
    st = round(sec * sr)
    en = min(N, st + len(sig))
    st2 = max(0, st)
    if st2 >= en:
        return
    aux[st2:en] += sig[st2 - st : en - st, None] * np.array([(1 - pan) ** 0.5, (1 + pan) ** 0.5])


def hit(f, w, pan=0, fac=1):
    s = f / 24
    t = par(0.87)
    j = fac * rng.uniform(0.91, 1.13)
    # Steel seats on the first closed frame, followed by a much lighter detent.
    low = (
        np.sin(2 * pi * j * (72 * t + 1.85 * (1 - np.exp(-44 * t))))
        * np.exp(-t * 16)
        * (1 - np.exp(-t * 680))
    )
    body = sum(
        np.sin(2 * pi * t * freq * j + phase) * amp * np.exp(-t * decay)
        for freq, phase, amp, decay in [
            (181, 0, 0.35, 24),
            (316, 0.2, 0.22, 33),
            (581, 0.7, 0.23, 19),
            (1183, 0, 0.14, 24),
            (2440, 0.5, 0.103, 38),
            (4348, 0.11, 0.05, 36),
        ]
    )
    tap = (
        band(t, 490, 8211) * np.exp(-t * 116) * 0.29 + band(t, 740, 2690) * np.exp(-t * 45) * 0.154
    )
    a = (low * 0.74 + body + tap) * (1 - np.exp(-t * 3200))
    put(s, a * w, pan)
    t = par(0.245)
    tick = (
        band(t, 2440, 7660) * 0.103
        + np.sin(t * 2 * pi * j * 1800) * 0.16
        + np.sin(t * 2 * pi * j * 590) * 0.17
    ) * np.exp(-t * 62)
    put(s + rng.uniform(0.037, 0.072), tick * w, pan)
    tally.append([f, "seat", round(w, 3)])


def servo(f, d, w, pan=0, pitch=1):
    t = par(d)
    x = t / d
    env = np.sin(np.pi * x) ** 1.43
    fr = (316 + 105 * np.sin(np.pi * x) + 84 * x) * pitch
    phase = np.cumsum(fr * 2 * pi / sr)
    hum = (np.sin(phase) + 0.22 * np.sin(phase * 2.017) + 0.17 * np.sin(phase * 4.19)) * 0.37
    sound = (hum + band(t, 1210, 3830) * 0.14 + band(t, 132, 740) * 0.27) * env
    put(f / 24 - d, sound * w, pan)
    tally.append([f, "servo", round(w, 3)])


def air(f, d, w, pan=0):
    t = par(d * 1.6)
    env = np.exp(-(((t - d) / (d * 0.38)) ** 2))
    hiss = band(t, 127, 623) * 0.52 + band(t, 830, 4730) * 0.17 + band(t, 4400, 9800) * 0.051
    put(f / 24 - d, hiss * w * env, pan)
    tally.append([f, "sweep", round(w, 3)])


air(23, 0.72, 0.106)
hit(24, 0.20, 0, 0.67)
air(95, 0.54, 0.071)
servo(125, 1.13, 0.038, -0.17, 1.9)
entries = [
    (126, 0.133, 0),
    (143, 0.067, 0.17),
    (161, 0.080, -0.18),
    (183, 0.098, 0.08),
    (209, 0.057, 0.07),
    (227, 0.093, 0),
    (252, 0.114, 0.006),
    (273, 0.061, 0),
    (380, 0.086, -0.22),
    (401, 0.124, 0),
    (423, 0.065, 0.2),
    (446, 0.096, -0.22),
    (472, 0.064, -0.133),
    (501, 0.086, 0.187),
    (539, 0.109, 0.28),
    (554, 0.128, -0.24),
    (569, 0.044, 0.06),
    (593, 0.082, 0.29),
    (613, 0.098, 0.11),
    (639, 0.118, -0.08),
    (657, 0.092, -0.203),
    (680, 0.061, -0.229),
    (712, 0.144, -0.136),
    (736, 0.063, 0.11),
    (757, 0.067, -0.11),
    (813, 0.096, 0.11),
    (838, 0.085, 0.24),
    (859, 0.084, -0.2),
    (883, 0.109, -0.179),
    (910, 0.129, 0.01),
    (932, 0.114, -0.05),
    (955, 0.088, 0.154),
    (978, 0.124, 0.13),
    (1000, 0.062, 0.2),
    (1045, 0.046, 0.01),
    (1109, 0.078, 0.04),
    (1146, 0.110, 0.128),
    (1167, 0.144, 0.175),
    (1204, 0.076, -0.082),
    (1245, 0.099, -0.012),
    (1275, 0.137, 0.027),
    (1305, 0.084, 0.012),
    (1324, 0.071, 0.14),
    (1356, 0.093, -0.16),
    (1379, 0.059, -0.2),
    (1406, 0.073, -0.06),
    (1446, 0.151, 0.07),
    (1475, 0.071, -0.12),
    (1526, 0.092, 0),
]
for f, w, pan in entries:
    hit(f, w, pan, 0.9 if w > 0.092 else 1.24)
    if w > 0.07:
        servo(f, rng.uniform(0.333, 0.623), 0.019 + w * 0.109, pan, rng.uniform(0.51, 1.78))
for fs in [range(284, 372, 12), range(762, 804, 8), range(1060, 1107, 7), range(1213, 1243, 8)]:
    for i, f in enumerate(fs):
        hit(f, 0.051, math.sin(i * 1.7) * 0.29, 1.49 + i * 0.049)
        servo(f, 0.196, 0.022, math.sin(i * 1.7) * 0.26, 1.8)
for f, w in [
    (188, 0.025),
    (247, 0.023),
    (381, 0.033),
    (478, 0.039),
    (550, 0.034),
    (603, 0.026),
    (762, 0.028),
    (835, 0.032),
    (1046, 0.033),
    (1146, 0.039),
    (1255, 0.025),
    (1445, 0.042),
    (1521, 0.068),
    (1568, 0.085),
]:
    air(f, 0.647 if f < 1500 else 1.239, w)
for f in [1570, 1609, 1634, 1668, 1706, 1734, 1750]:
    servo(f, 0.564, 0.022, 0.04, 0.58)
# Short stereo reflections in the assembly bay.
for j, sec in enumerate((0.026, 0.046, 0.071, 0.112, 0.158, 0.181, 0.223, 0.294, 0.361)):
    d = round(sec * sr)
    aux[d:] += aux[:-d, ::-1] * 0.12 * math.exp(-sec * 6.7)
fade = np.ones(N, "float32")
fade[-84000:] = np.linspace(1, 0, 84000) ** 1.5
fade[:1500] = np.linspace(0, 1, 1500)
music *= fade[:, None]
aux *= fade[:, None]
mixed = music + aux


def stats(name, data):
    print(
        name,
        "RMS",
        np.round(10 * np.log10((data.astype(float) ** 2).mean(axis=0)), 2),
        "peak",
        20 * np.log10(np.max(np.abs(data))),
    )


stats("source", src)
stats("bed", music)
stats("fx", aux)
wavfile.write("output/机械拟音.wav", sr, aux)
wavfile.write("output/参考片音乐与原声.wav", sr, music)
wavfile.write("output/联剪.wav", sr, mixed)
import csv

with open("output/拟音时间表.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.writer(fh)
    w.writerow(["帧号（0起）", "事件", "增益"])
    w.writerows(sorted(tally))
print("Cues", len(tally), flush=True)
