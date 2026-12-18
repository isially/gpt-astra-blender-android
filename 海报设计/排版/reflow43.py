from crop_gun import *
from PIL import ImageDraw, ImageFont
from functools import lru_cache

R = Image.Resampling.LANCZOS
k = 2880 / 540
z = lambda x: round(k * x)
empty = lambda: Image.new("RGBA", (2880, 2160))


def piece(label):
    p1 = parts[1]
    p2 = parts[2]
    if label == "logos":
        return parts[0]
    if label == "sign":
        return parts[3]
    if label == "title":
        return p1
    if label == "caption":
        return p2
    if label == "gpt":
        a = p1.crop((0, 0, 561, 187))
    if label == "astra":
        a = p1.crop((561, 0, 1038, 187))
    if label == "blender":
        a = p1.crop((0, 217, 1038, 476))
    if label == "gpta":
        a = p1.crop((0, 0, 1038, 187))
    if label == "upper":
        a = p2.crop((0, 0, 472, 84))
    if label == "lower":
        a = p2.crop((472, 0, 1038, 84))
    return a.crop(a.getbbox())


def put(im, label, x, y, w, h=None, shade=False):
    a = piece(label)
    h = h or (a.height / a.width * w)
    v = a.resize((z(w), z(h)), R)
    if shade:
        ma = v.getchannel("A")
        f = empty()
        f.paste(ma, (z(x), z(y) + z(1.2)))
        b = empty()
        b.putalpha(
            f.getchannel("R")
            .filter(ImageFilter.GaussianBlur(z(2.2)))
            .point(lambda i: round(i * 0.91))
        )
        im.alpha_composite(b)
    im.alpha_composite(v, (z(x), z(y)))


def final_art():
    layers = {}
    rows = [
        ("gpta", 21, 24, 164, 32, False),
        ("blender", 21, 65, 164, 40, False),
        ("logos", 21, 129, 79, None, False),
        ("caption", 304, 349, 214, 18, True),
        ("sign", 21, 346, 87, None, False),
    ]
    fg = empty()
    for r in rows:
        el = empty()
        put(el, *r)
        fg.alpha_composite(el)
        layers[r[0]] = el.getbbox()
    return fg, layers


def render():
    fg, layers = final_art()
    folder = Path("排版/4比3_原图重排")
    folder.mkdir(exist_ok=True)
    back = cleancrop()
    a = back.convert("RGBA")
    a.alpha_composite(fg)
    a = a.convert("RGB")
    fn = "4比3_原图重排"
    file = save(a, fn, 720)
    fg.save(folder / "文字与品牌.png")
    raw = np.asarray(hi)[:, 960:]
    poly = [
        (200, 12),
        (240, 12),
        (335, 41),
        (351, 114),
        (537, 114),
        (537, 202),
        (464, 250),
        (388, 326),
        (309, 326),
        (281, 357),
        (301, 405),
        (114, 405),
        (114, 341),
        (122, 264),
        (108, 193),
        (108, 136),
        (127, 114),
        (198, 114),
    ]
    mask = cv.fillPoly(
        np.zeros((2160, 2880), np.uint8), [np.round(np.asarray(poly) * k).astype(np.int32)], 1
    )
    changed = np.any(np.asarray(Image.open(file).convert("RGB")) != raw, axis=2)
    delta = int(np.sum(changed & mask.astype(bool)))
    print("protected region changed pixels", delta)
    assert delta == 0
    assert not np.any(
        changed & (np.array(fg.getchannel("A")) == 0) & (np.arange(2880)[None, :] > 544)
    )
    assert sha(ref) == data[ref.as_posix()]["sha256"]
    print("regions", layers)
    a.resize((336, 252), R).save("预览/4比3_原图重排_缩略.jpg", quality=95, subsampling=0)
    rec = {
        "title": title,
        "source": ref.as_posix(),
        "source_sha256": sha(ref),
        "crop": [960, 0, 3840, 2160],
        "protected_region_different_pixels": delta,
        "protected_polygon_540": poly,
        "type_bounds": layers,
        "output": file.as_posix(),
        "size": a.size,
        "sha256": sha(file),
    }
    (folder / "核验.json").write_text(
        json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf8"
    )
    print(file, file.stat().st_size)


if __name__ == "__main__":
    render()
