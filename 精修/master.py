from base import *
import torch
from torch.nn import functional as F
from concurrent.futures import ThreadPoolExecutor

torch.set_grad_enabled(False)
cv.setNumThreads(6)
torch.set_num_threads(2)
device = "cuda"


def ten(z):
    return torch.as_tensor(z, device=device, dtype=torch.float32)


def y(a):
    return 0.114 * a[:, 0:1] + 0.587 * a[:, 1:2] + 0.299 * a[:, 2:3]


def up(a, bi=False):
    return F.interpolate(
        a, scale_factor=2, mode="bilinear" if bi else "bicubic", align_corners=False
    )


def blur(a, r):
    return F.avg_pool2d(a, r, 1, r // 2, count_include_pad=False)


def soft(a, r):
    w = F.avg_pool2d(a, r, r)
    w = blur(blur(w, 5), 5)
    return F.interpolate(w, size=a.shape[-2:], mode="bilinear", align_corners=False)


def rgb(b, g, r):
    return ten([b, g, r]).reshape(1, 3, 1, 1)


def gray(i):
    return cv.cvtColor(frames[i], cv.COLOR_BGR2GRAY)


flow = cv.DISOpticalFlow_create(cv.DISOpticalFlow_PRESET_FAST)
flow.setFinestScale(1)
flow.setGradientDescentIterations(14)
flow.setVariationalRefinementIterations(4)


def optical(i):
    a = gray(i)
    out = []
    for j in (i - 1, i + 1):
        if j < 97 or j > 1802:
            continue
        b = gray(j)
        if np.abs(a[::8, ::8].astype(float) - b[::8, ::8]).mean() > 17:
            continue
        fld = flow.calc(a, b, None)
        out.append((b, fld))
    return out


xt = ten(np.arange(3840)).reshape(1, 1, 3840)
yt = ten(np.arange(2160)).reshape(1, 2160, 1)
xy = torch.stack(
    ((xt.expand(1, 2160, 3840) + 0.5) / 1920 - 1, (yt.expand(1, 2160, 3840) + 0.5) / 1080 - 1),
    dim=3,
)
unit = ten([1 / 960, 1 / 540])
radial = ((xt - 1920) / 2070) ** 2 + ((yt - 1050) / 1570) ** 2


# Preserve the anchor exposure. Motion compensated subpixel resampling of adjacent luma.
def process(i, fl, custom=None):
    a = ten(frames[i].copy() if custom is None else custom).permute(2, 0, 1)[None]
    b = up(a)
    luma = y(b)
    num = 0
    den = 1.0
    if len(fl):
        for bb, fld in fl:
            vec = up(ten(fld).permute(2, 0, 1)[None], True).permute(0, 2, 3, 1)
            other = F.grid_sample(
                ten(bb)[None, None],
                xy + vec * unit,
                mode="bicubic",
                padding_mode="border",
                align_corners=False,
            )
            err = other - luma
            # Reject disocclusions, changed wireframes and reflections in motion
            gate = 0.59 / (1 + 0.018 * blur(err.abs(), 5) ** 2 + 0.004 * err**2)
            num = num + err * gate
            den = den + gate
        b = b + num / den
    base = y(b)
    small = blur(blur(base, 5), 3)
    med = soft(base, 2)
    big = soft(base, 9)
    delta = (base - small) * 0.58 + (small - med) * 0.255 + (med - big) * 0.205
    # Symmetric soft clipping protects specular rims and existing deep blacks
    delta = 20 * torch.tanh(delta / 20) * (0.32 + 0.68 * (base / 32).clamp(0, 1))
    b = b + delta
    lum = y(b)
    sat = b - lum
    # Silver midtones against deep petrol; suppress blue in the warm exterior
    blend = max(0, min(1, (i - 1511) / 15))
    bright = (lum / 255).clamp(0, 1)
    skin = ((b[:, 2:3] - b[:, 0:1] - 20) / 76).clamp(0, 1)
    grad = (1 - bright).clamp(0, 1) * bright
    lift = lum + grad * (42 + 64 * (bright - 0.46)) - 3.0 * torch.sin(bright * pi * 2)
    mix = lift + sat * (1.087 - 0.142 * blend + 0.046 * skin)
    tint = rgb(11, 4, -7) * (1 - blend) + rgb(4, 2, -4) * blend
    shadow = ((1 - bright) ** 3) * (bright * 8).clamp(0, 1)
    mix = mix + shadow * tint * (1 - skin * 0.82) + grad * rgb(-3.2, 0.25, 6.6)
    mix = mix + skin * grad * rgb(-10, -10, 17)
    # Fine highlight diffusion and halation
    halo = soft((mix - 178).clamp(0, 90), 6) * 0.14 + soft((mix - 174).clamp(0, 90), 20) * 0.086
    mix = mix + halo * rgb(0.91, 0.98, 1.16)
    mix = mix * (1 - 0.071 * radial**1.44)
    mix = torch.where(mix > 224, 224 + 31 * torch.tanh((mix - 224) / 31), mix)
    mix = mix + 1.1
    return mix.clamp(0, 255).round().byte().squeeze().permute(1, 2, 0).contiguous().cpu().numpy()


if __name__ == "__main__":
    if sys.argv[1] == "test":
        for i in map(int, sys.argv[2:]):
            t = time.time()
            fl = optical(i)
            et = time.time()
            pic = process(i, fl)
            print(i, round(et - t, 3), round(time.time() - et, 3), flush=True)
            imsave("qa/m%d.jpg" % i, cv.resize(pic, (1152, 648), interpolation=cv.INTER_AREA), 96)
            imsave("qa/z%d.jpg" % i, pic[510:1410, 1300:2500], 97)
    else:
        a, b = map(int, sys.argv[1:3])
        runner = ThreadPoolExecutor(1)
        todo = runner.submit(optical, a)
        t = time.time()
        with open("output/uhd.raw", "r+b" if os.path.exists("output/uhd.raw") else "wb") as fh:
            fh.seek((a - 97) * 2160 * 3840 * 3)
            for i in range(a, b + 1):
                f = todo.result()
                if i < b:
                    todo = runner.submit(optical, i + 1)
                img = process(i, f)
                fh.write(memoryview(img))
                if i % 25 == 0:
                    print("UHD", i, round(time.time() - t, 2), flush=True)
        print("Done", b, flush=True)
